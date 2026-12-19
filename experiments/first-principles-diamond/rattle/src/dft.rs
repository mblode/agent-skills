// SPDX-License-Identifier: Apache-2.0

//! Plane-wave Kohn-Sham density functional theory for a crystal, from scratch.
//!
//! Atomic units throughout (Hartree, bohr). Electrons move in the field of
//! carbon ions described by the Goedecker-Teter-Hutter pseudopotential, an
//! analytic form with six published numbers for carbon, and interact through
//! the Hartree potential and Teter's Pade fit to the local density
//! approximation. The density is iterated to self-consistency by linear
//! mixing. There are no dependencies beyond the standard library.

use crate::complex::{C, ZERO, c, cis};
use crate::eigen::hermitian;
use crate::fft::fft3;
use crate::geometry::{V3, v};

const PI: f64 = core::f64::consts::PI;
pub const ANGSTROM: f64 = 1.0 / 0.529177210903;

/// Goedecker, Teter and Hutter, PRB 54, 1703 (1996): carbon, LDA (Pade).
pub struct Pseudo {
    pub z_ion: f64,
    pub r_loc: f64,
    pub c1: f64,
    pub c2: f64,
    pub r_s: f64,
    pub h_s: f64,
}

pub const CARBON: Pseudo = Pseudo {
    z_ion: 4.0,
    r_loc: 0.34883045,
    c1: -8.51377110,
    c2: 1.22843203,
    r_s: 0.30455321,
    h_s: 9.52284179,
};

/// Teter's Pade fit to the LDA exchange-correlation energy per electron.
pub fn lda_eps(n: f64) -> f64 {
    let rs = (3.0 / (4.0 * PI * n)).cbrt();
    let a = [0.4581652932831429, 2.217058676663745, 0.7405551735357053, 0.01968227878617998];
    let b = [1.0, 4.504130959426697, 1.110667363742916, 0.02359291751427506];
    let num = a[0] + rs * (a[1] + rs * (a[2] + rs * a[3]));
    let den = rs * (b[0] + rs * (b[1] + rs * (b[2] + rs * b[3])));
    -num / den
}

/// v_xc = d(n eps)/dn, by a central difference.
pub fn lda_v(n: f64) -> f64 {
    let h = 1e-4 * n;
    ((n + h) * lda_eps(n + h) - (n - h) * lda_eps(n - h)) / (2.0 * h)
}

/// f_xc = d v_xc / dn, the adiabatic LDA kernel.
pub fn lda_f(n: f64) -> f64 {
    let h = 1e-3 * n;
    (lda_v(n + h) - lda_v(n - h)) / (2.0 * h)
}

pub struct Crystal {
    pub cell: [V3; 3],
    pub recip: [V3; 3],
    pub volume: f64,
    pub atoms: Vec<V3>,
    pub pseudo: Pseudo,
    /// FFT grid points per axis; a power of two.
    pub n: usize,
    pub ecut: f64,
}

/// Two carbon atoms on the face-centred cubic lattice: diamond.
pub fn diamond(a_angstrom: f64, ecut: f64) -> Crystal {
    let a = a_angstrom * ANGSTROM;
    let h = a / 2.0;
    let cell = [v(0.0, h, h), v(h, 0.0, h), v(h, h, 0.0)];
    let volume = cell[0].dot(cell[1].cross(cell[2]));
    let k = 2.0 * PI / volume;
    let recip = [
        cell[1].cross(cell[2]).scale(k),
        cell[2].cross(cell[0]).scale(k),
        cell[0].cross(cell[1]).scale(k),
    ];
    let atoms = vec![v(0.0, 0.0, 0.0), v(a / 4.0, a / 4.0, a / 4.0)];
    Crystal { cell, recip, volume, atoms, pseudo: CARBON, n: 32, ecut }
}

/// Integer reciprocal-lattice coordinates and their grid index.
#[derive(Clone, Copy)]
pub struct Wave {
    pub m: [i32; 3],
    pub g: V3,
    pub slot: usize,
}

impl Crystal {
    pub fn g_of(&self, m: [i32; 3]) -> V3 {
        self.recip[0]
            .scale(m[0] as f64)
            .add(self.recip[1].scale(m[1] as f64))
            .add(self.recip[2].scale(m[2] as f64))
    }

    pub fn slot(&self, m: [i32; 3]) -> usize {
        let n = self.n as i32;
        let w = |x: i32| (((x % n) + n) % n) as usize;
        (w(m[0]) * self.n + w(m[1])) * self.n + w(m[2])
    }

    /// Integer coordinates of grid slot s, folded to -n/2..n/2.
    pub fn m_of(&self, s: usize) -> [i32; 3] {
        let n = self.n;
        let f = |x: usize| if x < n / 2 { x as i32 } else { x as i32 - n as i32 };
        [f(s / (n * n)), f((s / n) % n), f(s % n)]
    }

    /// Plane waves with kinetic energy below `cut` at wavevector k.
    pub fn basis(&self, k: V3, cut: f64) -> Vec<Wave> {
        let reach = 9;
        let mut out = Vec::new();
        for a in -reach..=reach {
            for b in -reach..=reach {
                for d in -reach..=reach {
                    let m = [a, b, d];
                    let g = self.g_of(m);
                    let kg = k.add(g);
                    if 0.5 * kg.dot(kg) <= cut {
                        assert!(a.abs() < self.n as i32 / 4 && b.abs() < self.n as i32 / 4
                                && d.abs() < self.n as i32 / 4, "FFT grid too small");
                        out.push(Wave { m, g, slot: self.slot(m) });
                    }
                }
            }
        }
        out
    }

    /// Fourier coefficients of the ionic local pseudopotential on the grid.
    /// The divergent G = 0 Coulomb part cancels against the electrons and only
    /// shifts every band equally, so it is dropped.
    pub fn local_potential(&self) -> Vec<C> {
        let p = &self.pseudo;
        let mut out = vec![ZERO; self.n * self.n * self.n];
        for s in 0..out.len() {
            let g = self.g_of(self.m_of(s));
            let g2 = g.dot(g);
            let x2 = g2 * p.r_loc * p.r_loc;
            let gauss = (-0.5 * x2).exp();
            let poly = (8.0 * PI * PI * PI).sqrt() * p.r_loc.powi(3)
                * (p.c1 + p.c2 * (3.0 - x2));
            let coulomb = if g2 > 1e-12 {
                -4.0 * PI * p.z_ion / g2
            } else {
                2.0 * PI * p.z_ion * p.r_loc * p.r_loc
            };
            let form = (coulomb + poly) * if g2 > 1e-12 { gauss } else { 1.0 } / self.volume;
            let mut sf = ZERO;
            for t in &self.atoms {
                sf = sf.add(cis(-g.dot(*t)));
            }
            out[s] = sf.scale(form);
        }
        out
    }

    /// Prefactor of the separable s-channel projector term.
    pub fn nonlocal_scale(&self) -> f64 {
        let p = &self.pseudo;
        4.0 * PI / self.volume * p.h_s * 2.0 * PI.sqrt() * p.r_s.powi(3)
    }

    /// beta_atom(G) = exp(-|k+G|^2 r_s^2 / 2) exp(-i G . tau), per atom.
    pub fn projectors(&self, k: V3, basis: &[Wave]) -> Vec<Vec<C>> {
        let r2 = self.pseudo.r_s * self.pseudo.r_s;
        self.atoms
            .iter()
            .map(|t| {
                basis
                    .iter()
                    .map(|w| {
                        let kg = k.add(w.g);
                        cis(-w.g.dot(*t)).scale((-0.5 * kg.dot(kg) * r2).exp())
                    })
                    .collect()
            })
            .collect()
    }

    /// The Kohn-Sham Hamiltonian at k as a dense Hermitian matrix.
    pub fn hamiltonian(&self, k: V3, basis: &[Wave], v_eff: &[C]) -> Vec<C> {
        let n = basis.len();
        let beta = self.projectors(k, basis);
        let a = self.nonlocal_scale();
        let mut h = vec![ZERO; n * n];
        for i in 0..n {
            for j in 0..n {
                let dm = [basis[i].m[0] - basis[j].m[0], basis[i].m[1] - basis[j].m[1],
                          basis[i].m[2] - basis[j].m[2]];
                let mut x = v_eff[self.slot(dm)];
                for b in &beta {
                    x = x.add(b[i].mul(b[j].conj()).scale(a));
                }
                h[i * n + j] = x;
            }
            let kg = k.add(basis[i].g);
            h[i * n + i] = h[i * n + i].add(c(0.5 * kg.dot(kg), 0.0));
        }
        // Hermitize away rounding.
        for i in 0..n {
            for j in 0..i {
                let avg = h[i * n + j].add(h[j * n + i].conj()).scale(0.5);
                h[i * n + j] = avg;
                h[j * n + i] = avg.conj();
            }
            h[i * n + i] = c(h[i * n + i].re, 0.0);
        }
        h
    }

    /// Periodic part of a Bloch state on the real-space grid:
    /// u(r) = sum_G c(G) e^(iG.r).
    pub fn to_grid(&self, basis: &[Wave], coef: &[C]) -> Vec<C> {
        let mut grid = vec![ZERO; self.n * self.n * self.n];
        for (w, x) in basis.iter().zip(coef) {
            grid[w.slot] = *x;
        }
        fft3(&mut grid, self.n, true);
        grid
    }

    /// Fourier coefficients of a real field on the grid.
    pub fn coefficients(&self, field: &[f64]) -> Vec<C> {
        let mut g: Vec<C> = field.iter().map(|&x| c(x, 0.0)).collect();
        fft3(&mut g, self.n, false);
        let scale = 1.0 / g.len() as f64;
        g.iter().map(|x| x.scale(scale)).collect()
    }

    /// Effective potential (ionic + Hartree + exchange-correlation) from a density.
    pub fn effective_potential(&self, v_ion: &[C], rho: &[f64]) -> Vec<C> {
        let rho_g = self.coefficients(rho);
        let vxc: Vec<f64> = rho.iter().map(|&n| lda_v(n.max(1e-10))).collect();
        let vxc_g = self.coefficients(&vxc);
        let mut out = vec![ZERO; rho.len()];
        for s in 0..rho.len() {
            let g = self.g_of(self.m_of(s));
            let g2 = g.dot(g);
            let hartree = if g2 > 1e-12 { rho_g[s].scale(4.0 * PI / g2) } else { ZERO };
            out[s] = v_ion[s].add(hartree).add(vxc_g[s]);
        }
        out
    }
}

/// A shifted Monkhorst-Pack grid, keeping one of each k, -k pair
/// (time reversal makes them equivalent). Weights sum to one.
pub fn k_grid(cr: &Crystal, size: usize) -> Vec<(V3, f64)> {
    let mut out = Vec::new();
    let w = 2.0 / (size * size * size) as f64;
    for a in 0..size {
        for b in 0..size {
            for d in 0..size {
                let f = |i: usize| (i as f64 + 0.5) / size as f64 - 0.5;
                let (fa, fb, fd) = (f(a), f(b), f(d));
                let first = if fa.abs() > 1e-9 { fa } else if fb.abs() > 1e-9 { fb } else { fd };
                if first > 0.0 {
                    let k = cr.recip[0].scale(fa).add(cr.recip[1].scale(fb)).add(cr.recip[2].scale(fd));
                    out.push((k, w));
                }
            }
        }
    }
    out
}

pub struct Ground {
    pub v_eff: Vec<C>,
    pub rho: Vec<f64>,
    pub iterations: usize,
}

/// Self-consistent field: guess a uniform density, solve, rebuild the
/// density from the occupied bands, mix, repeat.
pub fn ground_state(cr: &Crystal, k_size: usize, threads: usize, log: &dyn Fn(String)) -> Ground {
    let n3 = cr.n * cr.n * cr.n;
    let electrons = cr.pseudo.z_ion * cr.atoms.len() as f64;
    let occupied = (electrons / 2.0) as usize;
    let v_ion = cr.local_potential();
    let mut rho = vec![electrons / cr.volume; n3];
    let kpts = k_grid(cr, k_size);
    let mut iterations = 0;
    for it in 0..60 {
        iterations = it + 1;
        let v_eff = cr.effective_potential(&v_ion, &rho);
        let parts: Vec<Vec<f64>> = crate::parallel(threads, kpts.len(), |i| {
            let (k, w) = kpts[i];
            let basis = cr.basis(k, cr.ecut);
            let h = cr.hamiltonian(k, &basis, &v_eff);
            let (_, vecs) = hermitian(&h, basis.len(), occupied);
            let mut part = vec![0.0; n3];
            for vec in &vecs {
                let u = cr.to_grid(&basis, vec);
                for s in 0..n3 {
                    part[s] += 2.0 * w * u[s].norm2() / cr.volume;
                }
            }
            part
        });
        let mut out = vec![0.0; n3];
        for p in &parts {
            for s in 0..n3 {
                out[s] += p[s];
            }
        }
        let dv = cr.volume / n3 as f64;
        let change: f64 = out.iter().zip(&rho).map(|(a, b)| (a - b).abs()).sum::<f64>() * dv;
        let charge: f64 = out.iter().sum::<f64>() * dv;
        log(format!("scf {:2}: charge {:.6}, density change {:.2e}", it + 1, charge, change));
        for s in 0..n3 {
            rho[s] = 0.6 * rho[s] + 0.4 * out[s];
        }
        if change < 1e-6 {
            break;
        }
    }
    Ground { v_eff: cr.effective_potential(&v_ion, &rho), rho, iterations }
}

/// Bands at one k-point: energies (Hartree) and coefficients.
pub fn bands(cr: &Crystal, k: V3, v_eff: &[C], count: usize) -> (Vec<Wave>, Vec<f64>, Vec<Vec<C>>) {
    let basis = cr.basis(k, cr.ecut);
    let h = cr.hamiltonian(k, &basis, v_eff);
    let (e, vecs) = hermitian(&h, basis.len(), count);
    (basis, e, vecs)
}
