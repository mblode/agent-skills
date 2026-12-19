// SPDX-License-Identifier: Apache-2.0

//! Linear optical response of the crystal, from its Kohn-Sham bands.
//!
//! For each k-point the valence-to-conduction pairs give velocity matrix
//! elements <v|dH/dk|c> (the q -> 0 head, by k.p theory) and pair densities
//! <v|e^(-iG.r)|c> (the body). These build the symmetrized irreducible
//! polarizability, and the Dyson equation turns it into the macroscopic
//! dielectric function, at three levels:
//!   independent particles (no local fields), RPA with local fields, and
//!   TDDFT with the adiabatic LDA kernel and local fields.
//! Frequencies are real and below the gap, so no broadening is needed.

use crate::complex::{C, ZERO, c, inverse};
use crate::dft::{Crystal, Wave, bands, k_grid, lda_f};
use crate::geometry::V3;

const PI: f64 = core::f64::consts::PI;
pub const HARTREE_EV: f64 = 27.211386245988;

pub struct Spectrum {
    /// Photon energies in Hartree; the first is 0.
    pub omega: Vec<f64>,
    pub no_local_fields: Vec<f64>,
    pub rpa: Vec<f64>,
    pub alda: Vec<f64>,
    /// Absorption Im eps(w) without local fields, on 0..30 eV, 0.05 eV steps.
    pub absorption: Vec<(f64, f64)>,
    pub gap_ev: f64,
}

struct Sums {
    head: Vec<[f64; 3]>,           // [freq][direction]
    wing: Vec<[Vec<C>; 3]>,        // [freq][direction][G]
    body: Vec<Vec<C>>,             // [freq][G * nG + G']
    absorption: Vec<f64>,
    vbm: f64,
    cbm: f64,
}

fn component(x: V3, a: usize) -> f64 {
    match a {
        0 => x.x,
        1 => x.y,
        _ => x.z,
    }
}

/// Plane waves for local fields: |G|^2 / 2 below `cut`, with G = 0 first.
fn field_waves(cr: &Crystal, cut: f64) -> Vec<Wave> {
    let mut w = cr.basis(V3 { x: 0.0, y: 0.0, z: 0.0 }, cut);
    w.sort_by(|a, b| a.g.dot(a.g).partial_cmp(&b.g.dot(b.g)).unwrap());
    w
}

pub fn respond(cr: &Crystal, v_eff: &[C], rho: &[f64], k_size: usize, n_bands: usize,
               lfe_cut: f64, omega: &[f64], threads: usize) -> Spectrum {
    let fields = field_waves(cr, lfe_cut);
    let ng = fields.len();
    let neg: Vec<usize> = fields
        .iter()
        .map(|w| fields.iter().position(|u| u.m == [-w.m[0], -w.m[1], -w.m[2]]).unwrap())
        .collect();
    let occupied = (cr.pseudo.z_ion * cr.atoms.len() as f64 / 2.0) as usize;
    let kpts = k_grid(cr, k_size);
    let a_nl = cr.nonlocal_scale();
    let r2 = cr.pseudo.r_s * cr.pseudo.r_s;
    let nf = omega.len();
    let de = 0.05 / HARTREE_EV;
    let n_abs = 600;

    let parts = crate::parallel(threads, threads, |t| {
        let mut s = Sums {
            head: vec![[0.0; 3]; nf],
            wing: (0..nf).map(|_| [vec![ZERO; ng], vec![ZERO; ng], vec![ZERO; ng]]).collect(),
            body: vec![vec![ZERO; ng * ng]; nf],
            absorption: vec![0.0; n_abs],
            vbm: f64::NEG_INFINITY,
            cbm: f64::INFINITY,
        };
        let mut i = t;
        while i < kpts.len() {
            let (k, w) = kpts[i];
            i += threads;
            let (basis, e, vecs) = bands(cr, k, v_eff, n_bands);
            s.vbm = s.vbm.max(e[occupied - 1]);
            s.cbm = s.cbm.min(e[occupied]);
            let beta = cr.projectors(k, &basis);
            // Projections of every band onto each atom's projector, plain and
            // weighted by (k+G)_a, for the nonlocal part of the velocity.
            let proj: Vec<Vec<(C, [C; 3])>> = vecs
                .iter()
                .map(|vec| {
                    beta.iter()
                        .map(|b| {
                            let mut p = ZERO;
                            let mut q = [ZERO; 3];
                            for (j, w) in basis.iter().enumerate() {
                                let x = b[j].cmul(vec[j]);
                                p = p.add(x);
                                let kg = k.add(w.g);
                                for a in 0..3 {
                                    q[a] = q[a].add(x.scale(component(kg, a)));
                                }
                            }
                            (p, q)
                        })
                        .collect()
                })
                .collect();
            // Where G2 - G lands on the grid, for every basis wave and field wave.
            let shifted: Vec<Vec<usize>> = fields
                .iter()
                .map(|f| {
                    basis
                        .iter()
                        .map(|w| cr.slot([w.m[0] - f.m[0], w.m[1] - f.m[1], w.m[2] - f.m[2]]))
                        .collect()
                })
                .collect();
            for vb in 0..occupied {
                let mut grid_v = vec![ZERO; cr.n * cr.n * cr.n];
                for (j, w) in basis.iter().enumerate() {
                    grid_v[w.slot] = vecs[vb][j];
                }
                for cb in occupied..vecs.len() {
                    let wcv = e[cb] - e[vb];
                    // Velocity <v| dH/dk_a |c>: kinetic plus nonlocal.
                    let mut vel = [ZERO; 3];
                    for (j, w) in basis.iter().enumerate() {
                        let x = vecs[vb][j].cmul(vecs[cb][j]);
                        let kg = k.add(w.g);
                        for a in 0..3 {
                            vel[a] = vel[a].add(x.scale(component(kg, a)));
                        }
                    }
                    for at in 0..beta.len() {
                        let (pv, qv) = proj[vb][at];
                        let (pc, qc) = proj[cb][at];
                        for a in 0..3 {
                            let nl = qv[a].cmul(pc).add(pv.cmul(qc[a]));
                            vel[a] = vel[a].add(nl.scale(-a_nl * r2));
                        }
                    }
                    // Pair densities rho(G) = <v|e^(-iG.r)|c> for G != 0.
                    let mut rho_g = vec![ZERO; ng];
                    for gi in 1..ng {
                        let mut x = ZERO;
                        for (j, &sl) in shifted[gi].iter().enumerate() {
                            x = x.add(grid_v[sl].cmul(vecs[cb][j]));
                        }
                        rho_g[gi] = x;
                    }
                    // Absorption (no local fields), Gaussian broadened.
                    let v2 = (vel[0].norm2() + vel[1].norm2() + vel[2].norm2()) / 3.0;
                    let bin = (wcv / de) as isize;
                    for b in (bin - 6).max(1)..(bin + 7).min(n_abs as isize) {
                        let x = b as f64 * de;
                        let g = (-0.5 * ((x - wcv) / (2.0 * de)).powi(2)).exp()
                            / ((2.0 * PI).sqrt() * 2.0 * de);
                        s.absorption[b as usize] += w * 8.0 * PI * PI / (cr.volume * x * x) * v2 * g;
                    }
                    // Both members of the time-reversal pair k, -k.
                    for partner in 0..2 {
                        let r: Vec<C> = if partner == 0 {
                            rho_g.clone()
                        } else {
                            (0..ng).map(|gi| if gi == 0 { ZERO } else { rho_g[neg[gi]].conj() }).collect()
                        };
                        let heads: [C; 3] = if partner == 0 {
                            [vel[0].scale(1.0 / wcv), vel[1].scale(1.0 / wcv), vel[2].scale(1.0 / wcv)]
                        } else {
                            [vel[0].conj().scale(-1.0 / wcv), vel[1].conj().scale(-1.0 / wcv),
                             vel[2].conj().scale(-1.0 / wcv)]
                        };
                        for f in 0..nf {
                            let wt = 0.5 * w * (2.0 / cr.volume) * 2.0 * wcv
                                / (wcv * wcv - omega[f] * omega[f]);
                            for a in 0..3 {
                                s.head[f][a] += wt * heads[a].norm2();
                                for gj in 1..ng {
                                    s.wing[f][a][gj] = s.wing[f][a][gj].add(heads[a].mul(r[gj].conj()).scale(wt));
                                }
                            }
                            let body = &mut s.body[f];
                            for gi in 1..ng {
                                let ri = r[gi].scale(wt);
                                for gj in 1..ng {
                                    body[gi * ng + gj] = body[gi * ng + gj].add(ri.mul(r[gj].conj()));
                                }
                            }
                        }
                    }
                }
            }
        }
        s
    });

    // Gather the threads' sums.
    let mut head = vec![[0.0; 3]; nf];
    let mut wing: Vec<[Vec<C>; 3]> = (0..nf).map(|_| [vec![ZERO; ng], vec![ZERO; ng], vec![ZERO; ng]]).collect();
    let mut body = vec![vec![ZERO; ng * ng]; nf];
    let mut absorption = vec![0.0; n_abs];
    let (mut vbm, mut cbm) = (f64::NEG_INFINITY, f64::INFINITY);
    for p in &parts {
        for f in 0..nf {
            for a in 0..3 {
                head[f][a] += p.head[f][a];
                for g in 0..ng {
                    wing[f][a][g] = wing[f][a][g].add(p.wing[f][a][g]);
                }
            }
            for g in 0..ng * ng {
                body[f][g] = body[f][g].add(p.body[f][g]);
            }
        }
        for b in 0..n_abs {
            absorption[b] += p.absorption[b];
        }
        vbm = vbm.max(p.vbm);
        cbm = cbm.min(p.cbm);
    }

    // ALDA kernel f_xc(G - G'), symmetrized by the Coulomb square roots.
    let fxc: Vec<f64> = rho.iter().map(|&n| lda_f(n.max(1e-10))).collect();
    let fxc_g = cr.coefficients(&fxc);
    let sqrt_v: Vec<f64> = fields
        .iter()
        .enumerate()
        .map(|(i, w)| if i == 0 { (4.0 * PI).sqrt() } else { (4.0 * PI).sqrt() / w.g.dot(w.g).sqrt() })
        .collect();
    let mut kernel = vec![ZERO; ng * ng];
    for i in 1..ng {
        for j in 1..ng {
            let m = [fields[i].m[0] - fields[j].m[0], fields[i].m[1] - fields[j].m[1],
                     fields[i].m[2] - fields[j].m[2]];
            kernel[i * ng + j] = fxc_g[cr.slot(m)].scale(1.0 / (sqrt_v[i] * sqrt_v[j]));
        }
    }

    let (mut nlf, mut rpa, mut alda) = (vec![0.0; nf], vec![0.0; nf], vec![0.0; nf]);
    for f in 0..nf {
        for a in 0..3 {
            // S = v^1/2 X v^1/2, Hermitian.
            let mut s = vec![ZERO; ng * ng];
            s[0] = c(head[f][a], 0.0);
            for j in 1..ng {
                s[j] = wing[f][a][j];
                s[j * ng] = wing[f][a][j].conj();
                for i in 1..ng {
                    s[i * ng + j] = body[f][i * ng + j];
                }
            }
            for i in 0..ng {
                for j in 0..ng {
                    s[i * ng + j] = s[i * ng + j].scale(sqrt_v[i] * sqrt_v[j]);
                }
            }
            nlf[f] += (1.0 + s[0].re) / 3.0;
            let mut eps = s.clone();
            for i in 0..ng {
                eps[i * ng + i] = eps[i * ng + i].add(c(1.0, 0.0));
            }
            rpa[f] += (1.0 / inverse(&eps, ng)[0].re) / 3.0;
            // M = 1 + S (1 + K); chi = -M^-1 S; eps_M = 1 / (1 + chi_00).
            let mut m = vec![ZERO; ng * ng];
            for i in 0..ng {
                for j in 0..ng {
                    let mut x = s[i * ng + j];
                    for l in 0..ng {
                        x = x.add(s[i * ng + l].mul(kernel[l * ng + j]));
                    }
                    m[i * ng + j] = x;
                }
                m[i * ng + i] = m[i * ng + i].add(c(1.0, 0.0));
            }
            let mi = inverse(&m, ng);
            let mut chi00 = ZERO;
            for l in 0..ng {
                chi00 = chi00.sub(mi[l].mul(s[l * ng]));
            }
            alda[f] += (1.0 / (1.0 + chi00.re)) / 3.0;
        }
    }
    let absorption = (0..n_abs).map(|b| (b as f64 * de * HARTREE_EV, absorption[b])).collect();
    Spectrum { omega: omega.to_vec(), no_local_fields: nlf, rpa, alda, absorption,
               gap_ev: (cbm - vbm) * HARTREE_EV }
}
