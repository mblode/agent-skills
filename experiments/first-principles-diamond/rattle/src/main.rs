// SPDX-License-Identifier: Apache-2.0

//! A diamond from first principles, in Rattle's Rust dialect, with no
//! dependencies beyond the standard library.
//!
//! Two carbon atoms on the diamond lattice go in. Plane-wave density
//! functional theory (dft.rs) finds the electrons; linear response (optics.rs)
//! finds the dielectric function and so the refractive index n(lambda); a
//! spectral path tracer (light.rs, geometry.rs) follows light through a round
//! brilliant cut with Fresnel reflection, Snell refraction and total internal
//! reflection, and the CIE observer turns the spectra into a picture.
//!
//!     diamond atoms [ECUT_HA K_SCF K_OPTICS LFE_EV]   report the optics
//!     diamond pipeline SIZE SAMPLES > stone.ppm       atoms to picture
//!     diamond render gpaw|experiment|glass SIZE SAMPLES > stone.ppm

#![dialect(Rust)]

mod complex;
mod dft;
mod eigen;
mod fft;
mod geometry;
mod index;
mod light;
mod optics;

use geometry::{Plane, V3, enter, leave, v};
use light::{Dice, Lamp, fresnel, observer, planck, reflect, refract, sky};
use std::io::Write;

const USAGE: &str = "usage: diamond atoms [ECUT_HA K_SCF K_OPTICS LFE_EV] | pipeline SIZE SAMPLES | render gpaw|experiment|glass SIZE SAMPLES";
const LAM0: f64 = 380.0;
const LAM1: f64 = 780.0;
const KELVIN: f64 = 6500.0;
const THREADS: u32 = 8;

/// Linear interpolation in the index table, clamped at the ends.
fn lookup(lam: f64, table: &[(f64, f64)]) -> f64 {
    if lam <= table[0].0 {
        return table[0].1;
    }
    for w in table.windows(2) {
        let ((l0, n0), (l1, n1)) = (w[0], w[1]);
        if lam <= l1 {
            return n0 + (n1 - n0) * (lam - l0) / (l1 - l0);
        }
    }
    table[table.len() - 1].1
}

/// Peter (1923), diamond, wavelength in micrometres squared.
fn sellmeier(lam_nm: f64) -> f64 {
    let l2 = (lam_nm / 1000.0) * (lam_nm / 1000.0);
    (1.0 + 0.3306 * l2 / (l2 - 0.1750 * 0.1750) + 4.3356 * l2 / (l2 - 0.1060 * 0.1060)).sqrt()
}

fn index_table(name: &str) -> Option<Vec<(f64, f64)>> {
    let lams = (0..81).map(|i| 380.0 + 5.0 * i as f64);
    match name {
        "gpaw" => Some(index::LAMBDA_NM.iter().copied().zip(index::N_DFT.iter().copied()).collect()),
        "experiment" => Some(lams.map(|l| (l, sellmeier(l))).collect()),
        "glass" => Some(lams.map(|l| (l, 1.52)).collect()),
        _ => None,
    }
}

struct Shot {
    eye: V3,
    ahead: V3,
    right: V3,
    up: V3,
    half: f64,
}

/// Radiance along one ray at one wavelength.
fn trace(mut o: V3, mut d: V3, n: f64, stone: &[Plane], lamps: &[Lamp], ahead: V3, dice: &mut Dice) -> f64 {
    let (mut t, mut facet) = match enter(o, d, stone) {
        Some(hit) => hit,
        None => return sky(d, ahead, lamps),
    };
    let mut inside = false;
    for _ in 0..64 {
        o = o.add(d.scale(t));
        let mut normal = stone[facet].normal;
        let eta = if inside {
            normal = normal.scale(-1.0);
            1.0 / n
        } else {
            n
        };
        let cos_i = -d.dot(normal);
        let (reflectance, cos_t) = fresnel(cos_i, eta);
        if dice.next() < reflectance {
            d = reflect(d, normal, cos_i);
        } else {
            d = refract(d, normal, cos_i, cos_t, eta);
            inside = !inside;
        }
        d = d.unit();
        if !inside {
            return sky(d, ahead, lamps);
        }
        let (next_t, next_facet) = leave(o, d, stone);
        t = next_t;
        facet = next_facet;
    }
    0.0
}

/// Rows `first, first + THREADS, ...` of the picture, as CIE XYZ.
fn rows(first: u32, size: u32, samples: u32, table: Vec<(f64, f64)>) -> Vec<(u32, Vec<V3>)> {
    let stone = geometry::brilliant();
    let lamps = light::studio();
    let shot = camera();
    let mut white = 0.0;
    for j in 0..400 {
        let lam = LAM0 + j as f64 + 0.5;
        white += planck(lam, KELVIN) * observer(lam).y;
    }
    white /= 400.0;
    let mut out = Vec::new();
    let mut y = first;
    while y < size {
        let mut dice = Dice::new(7 + y as u64);
        let mut line = Vec::new();
        for x in 0..size {
            let mut xyz = v(0.0, 0.0, 0.0);
            for s in 0..samples {
                let u = (2.0 * (x as f64 + dice.next()) / size as f64 - 1.0) * shot.half;
                let w = (1.0 - 2.0 * (y as f64 + dice.next()) / size as f64) * shot.half;
                let d = shot.ahead.add(shot.right.scale(u)).add(shot.up.scale(w)).unit();
                let lam = LAM0 + (LAM1 - LAM0) * (s as f64 + dice.next()) / samples as f64;
                let n = lookup(lam, &table);
                let radiance = trace(shot.eye, d, n, &stone, &lamps, shot.ahead, &mut dice);
                xyz = xyz.add(observer(lam).scale(radiance * planck(lam, KELVIN) / white));
            }
            line.push(xyz.scale(1.0 / samples as f64));
        }
        out.push((y, line));
        y += THREADS;
    }
    out
}

/// 28 degrees off vertical, seven radii away.
fn camera() -> Shot {
    let el = (90.0f64 - 28.0).to_radians();
    let eye = v(0.0, -el.cos(), el.sin()).scale(7.0);
    let ahead = eye.scale(-1.0).unit();
    let right = ahead.cross(v(0.0, 0.0, 1.0)).unit();
    let up = right.cross(ahead);
    Shot { eye, ahead, right, up, half: 9.5f64.to_radians().tan() }
}

/// XYZ to an 8-bit sRGB byte, with a gentle highlight roll-off.
fn srgb(xyz: V3) -> [u8; 3] {
    let m = [
        [3.2406, -1.5372, -0.4986],
        [-0.9689, 1.8758, 0.0415],
        [0.0557, -0.2040, 1.0570],
    ];
    let mut px = [0u8; 3];
    for c in 0..3 {
        let mut l = (m[c][0] * xyz.x + m[c][1] * xyz.y + m[c][2] * xyz.z).max(0.0);
        l = l / (1.0 + l / 6.0);
        let e = if l <= 0.0031308 { 12.92 * l } else { 1.055 * l.powf(1.0 / 2.4) - 0.055 };
        px[c] = (e.min(1.0).max(0.0) * 255.0 + 0.5) as u8;
    }
    px
}

/// Run f(0), ..., f(count - 1) on `threads` scoped threads, in order.
pub fn parallel<T: Send, F: Fn(usize) -> T + Sync>(threads: usize, count: usize, f: F) -> Vec<T> {
    let mut out: Vec<Option<T>> = (0..count).map(|_| None).collect();
    std::thread::scope(|scope| {
        let f = &f;
        let workers: Vec<_> = (0..threads.min(count))
            .map(|t| {
                scope.spawn(move || {
                    let mut mine = Vec::new();
                    let mut i = t;
                    while i < count {
                        mine.push((i, f(i)));
                        i += threads;
                    }
                    mine
                })
            })
            .collect();
        for worker in workers {
            for (i, x) in worker.join().unwrap() {
                out[i] = Some(x);
            }
        }
    });
    out.into_iter().map(|x| x.unwrap()).collect()
}

/// Carbon atoms to refractive index. Returns (lambda nm, n) with TDDFT-ALDA
/// local fields, and prints a report to standard error.
fn atoms_to_index(ecut: f64, k_scf: usize, k_optics: usize, lfe_ev: f64) -> Vec<(f64, f64)> {
    let log = |s: String| eprintln!("{s}");
    let crystal = dft::diamond(3.567, ecut);
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    log(format!("diamond: a = 3.567 A, {} atoms, cell {:.3} bohr^3, cutoff {ecut} Ha, {threads} threads",
                crystal.atoms.len(), crystal.volume));
    let ground = dft::ground_state(&crystal, k_scf, threads, &log);
    let gamma = geometry::v(0.0, 0.0, 0.0);
    let (_, e, _) = dft::bands(&crystal, gamma, &ground.v_eff, 8);
    let ev = optics::HARTREE_EV;
    log(format!("Gamma: valence top {:.3} eV, conduction bottom {:.3} eV, direct gap {:.3} eV",
                e[3] * ev, e[4] * ev, (e[4] - e[3]) * ev));
    let lams: Vec<f64> = (0..21).map(|i| 380.0 + 20.0 * i as f64).collect();
    let mut omega = vec![0.0];
    omega.extend(lams.iter().map(|l| 1239.841984 / l / ev));
    let spec = optics::respond(&crystal, &ground.v_eff, &ground.rho, k_optics, 48,
                               lfe_ev / ev, &omega, threads);
    log(format!("gap on the optics mesh {:.3} eV", spec.gap_ev));
    log(format!("eps_inf: no local fields {:.4}, RPA {:.4}, TDDFT-ALDA {:.4}",
                spec.no_local_fields[0], spec.rpa[0], spec.alda[0]));
    println!("# lambda_nm n_no_local_fields n_rpa n_alda");
    for (i, l) in lams.iter().enumerate() {
        println!("{l:.1} {:.5} {:.5} {:.5}", spec.no_local_fields[i + 1].sqrt(),
                 spec.rpa[i + 1].sqrt(), spec.alda[i + 1].sqrt());
    }
    println!("# absorption: eV im_eps_no_local_fields");
    for (x, y) in &spec.absorption {
        println!("A {x:.3} {y:.5}");
    }
    lams.iter().enumerate().map(|(i, &l)| (l, spec.alda[i + 1].sqrt())).collect()
}

fn write_picture(table: Vec<(f64, f64)>, size: u32, samples: u32) {
    let workers: Vec<_> = (0..THREADS)
        .map(|first| {
            let table = table.clone();
            std::thread::spawn(move || rows(first, size, samples, table))
        })
        .collect();
    let mut picture = vec![Vec::new(); size as usize];
    for worker in workers {
        for (y, line) in worker.join().unwrap() {
            picture[y as usize] = line;
        }
    }
    let mut file = format!("P6 {size} {size} 255\n").into_bytes();
    for line in &picture {
        for xyz in line {
            file.extend_from_slice(&srgb(*xyz));
        }
    }
    std::io::stdout().write_all(&file).unwrap();
}

/// Numbers to compare against independent references (libxc, numpy).
fn selftest() {
    for n in [0.01, 0.1, 0.5, 1.0] {
        println!("lda {n} {:.8} {:.8}", dft::lda_eps(n), dft::lda_v(n));
    }
    let size = 7;
    let mut h = vec![complex::ZERO; size * size];
    for i in 0..size {
        for j in 0..size {
            let re = ((i * 7 + j * 3) % 11) as f64 / 5.0 + ((j * 7 + i * 3) % 11) as f64 / 5.0;
            let im = if i == j { 0.0 } else { ((i * 2 + j * 9) % 13) as f64 / 6.0 - ((j * 2 + i * 9) % 13) as f64 / 6.0 };
            h[i * size + j] = complex::c(re, im);
        }
    }
    let (e, vecs) = eigen::hermitian(&h, size, size);
    println!("eig {}", e.iter().map(|x| format!("{x:.10}")).collect::<Vec<_>>().join(" "));
    let mut worst: f64 = 0.0;
    for (lam, v) in e.iter().zip(&vecs) {
        for i in 0..size {
            let mut x = complex::ZERO;
            for j in 0..size {
                x = x.add(h[i * size + j].mul(v[j]));
            }
            worst = worst.max(x.sub(v[i].scale(*lam)).norm2().sqrt());
        }
    }
    println!("eig residual {worst:.2e}");
    let n = 8;
    let orig: Vec<complex::C> = (0..n * n * n).map(|i| complex::c((i as f64 * 0.37).sin(), (i as f64 * 0.11).cos())).collect();
    let mut a = orig.clone();
    fft::fft3(&mut a, n, false);
    fft::fft3(&mut a, n, true);
    let err = a.iter().zip(&orig).map(|(x, y)| x.scale(1.0 / (n * n * n) as f64).sub(*y).norm2()).fold(0.0, f64::max);
    println!("fft roundtrip {:.2e}", err.sqrt());
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let num = |at: usize, default: f64| -> f64 {
        args.get(at).map(|s| s.parse().expect(USAGE)).unwrap_or(default)
    };
    match args.get(1).map(|s| s.as_str()) {
        Some("atoms") => {
            atoms_to_index(num(2, 20.0), num(3, 4.0) as usize, num(4, 12.0) as usize, num(5, 200.0));
        }
        Some("pipeline") => {
            let table = atoms_to_index(20.0, 4, 12, 200.0);
            write_picture(table, num(2, 640.0) as u32, num(3, 256.0) as u32);
        }
        Some("selftest") => selftest(),
        Some("render") => {
            let table = index_table(args.get(2).expect(USAGE)).expect(USAGE);
            write_picture(table, num(3, 640.0) as u32, num(4, 256.0) as u32);
        }
        _ => {
            eprintln!("{USAGE}");
            std::process::exit(2);
        }
    }
}
