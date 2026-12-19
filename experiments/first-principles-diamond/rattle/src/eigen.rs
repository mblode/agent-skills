// SPDX-License-Identifier: Apache-2.0

//! Eigenvalues and eigenvectors of a Hermitian matrix, with no LAPACK.
//!
//! A Hermitian H = A + iB becomes the real symmetric [[A, -B], [B, A]], whose
//! spectrum is H's with every eigenvalue doubled. Householder reduction to
//! tridiagonal form and the implicit QL algorithm diagonalize it; each real
//! eigenvector (x, y) is the complex vector x + iy, and Gram-Schmidt inside a
//! degenerate cluster keeps one complex vector per pair.

use crate::complex::{C, ZERO, c};

/// Householder tridiagonalization of a symmetric matrix (row-major). On
/// return `a` holds the orthogonal transform, `d` the diagonal, `e` the
/// subdiagonal in e[1..].
fn tred2(a: &mut [f64], n: usize, d: &mut [f64], e: &mut [f64]) {
    for i in (1..n).rev() {
        let l = i - 1;
        let mut h = 0.0;
        if l > 0 {
            let mut scale = 0.0;
            for k in 0..=l {
                scale += a[i * n + k].abs();
            }
            if scale == 0.0 {
                e[i] = a[i * n + l];
            } else {
                for k in 0..=l {
                    a[i * n + k] /= scale;
                    h += a[i * n + k] * a[i * n + k];
                }
                let f = a[i * n + l];
                let g = if f >= 0.0 { -h.sqrt() } else { h.sqrt() };
                e[i] = scale * g;
                h -= f * g;
                a[i * n + l] = f - g;
                let mut f = 0.0;
                for j in 0..=l {
                    a[j * n + i] = a[i * n + j] / h;
                    let mut g = 0.0;
                    for k in 0..=j {
                        g += a[j * n + k] * a[i * n + k];
                    }
                    for k in j + 1..=l {
                        g += a[k * n + j] * a[i * n + k];
                    }
                    e[j] = g / h;
                    f += e[j] * a[i * n + j];
                }
                let hh = f / (h + h);
                for j in 0..=l {
                    let f = a[i * n + j];
                    let g = e[j] - hh * f;
                    e[j] = g;
                    for k in 0..=j {
                        a[j * n + k] -= f * e[k] + g * a[i * n + k];
                    }
                }
            }
        } else {
            e[i] = a[i * n + l];
        }
        d[i] = h;
    }
    d[0] = 0.0;
    e[0] = 0.0;
    for i in 0..n {
        if d[i] != 0.0 {
            for j in 0..i {
                let mut g = 0.0;
                for k in 0..i {
                    g += a[i * n + k] * a[k * n + j];
                }
                for k in 0..i {
                    a[k * n + j] -= g * a[k * n + i];
                }
            }
        }
        d[i] = a[i * n + i];
        a[i * n + i] = 1.0;
        for j in 0..i {
            a[j * n + i] = 0.0;
            a[i * n + j] = 0.0;
        }
    }
}

fn pythag(a: f64, b: f64) -> f64 {
    (a * a + b * b).sqrt()
}

/// Implicit QL on a tridiagonal matrix. `z` holds eigenvectors as rows
/// (z[i * n + k] is component k of vector i), updated alongside.
fn tqli(d: &mut [f64], e: &mut [f64], n: usize, z: &mut [f64]) {
    for i in 1..n {
        e[i - 1] = e[i];
    }
    e[n - 1] = 0.0;
    for l in 0..n {
        let mut iter = 0;
        loop {
            let mut m = l;
            while m + 1 < n {
                let dd = d[m].abs() + d[m + 1].abs();
                if e[m].abs() <= f64::EPSILON * dd {
                    break;
                }
                m += 1;
            }
            if m == l {
                break;
            }
            iter += 1;
            assert!(iter < 100, "QL did not converge");
            let mut g = (d[l + 1] - d[l]) / (2.0 * e[l]);
            let mut r = pythag(g, 1.0);
            g = d[m] - d[l] + e[l] / (g + if g >= 0.0 { r } else { -r });
            let (mut s, mut cs, mut p) = (1.0, 1.0, 0.0);
            let mut i = m;
            let mut deflated = false;
            while i > l {
                i -= 1;
                let f = s * e[i];
                let b = cs * e[i];
                r = pythag(f, g);
                e[i + 1] = r;
                if r == 0.0 {
                    d[i + 1] -= p;
                    e[m] = 0.0;
                    deflated = true;
                    break;
                }
                s = f / r;
                cs = g / r;
                g = d[i + 1] - p;
                r = (d[i] - g) * s + 2.0 * cs * b;
                p = s * r;
                d[i + 1] = g + p;
                g = cs * r - b;
                let (lo, hi) = z.split_at_mut((i + 1) * n);
                let zi = &mut lo[i * n..(i + 1) * n];
                let zj = &mut hi[..n];
                for k in 0..n {
                    let f = zj[k];
                    zj[k] = s * zi[k] + cs * f;
                    zi[k] = cs * zi[k] - s * f;
                }
            }
            if deflated {
                continue;
            }
            d[l] -= p;
            e[l] = g;
            e[m] = 0.0;
        }
    }
}

/// Lowest `want` eigenpairs of the n by n Hermitian matrix h (row-major),
/// eigenvalues ascending, each eigenvector of unit norm.
pub fn hermitian(h: &[C], n: usize, want: usize) -> (Vec<f64>, Vec<Vec<C>>) {
    let m = 2 * n;
    let mut a = vec![0.0; m * m];
    for i in 0..n {
        for j in 0..n {
            let x = h[i * n + j];
            a[i * m + j] = x.re;
            a[(i + n) * m + j + n] = x.re;
            a[i * m + j + n] = -x.im;
            a[(i + n) * m + j] = x.im;
        }
    }
    let mut d = vec![0.0; m];
    let mut e = vec![0.0; m];
    tred2(&mut a, m, &mut d, &mut e);
    // Rows of the transpose are the transform's columns.
    let mut z = vec![0.0; m * m];
    for i in 0..m {
        for k in 0..m {
            z[i * m + k] = a[k * m + i];
        }
    }
    drop(a);
    tqli(&mut d, &mut e, m, &mut z);

    let mut order: Vec<usize> = (0..m).collect();
    order.sort_by(|&x, &y| d[x].partial_cmp(&d[y]).unwrap());
    let mut values: Vec<f64> = Vec::new();
    let mut vectors: Vec<Vec<C>> = Vec::new();
    for &idx in &order {
        if values.len() == want {
            break;
        }
        let row = &z[idx * m..(idx + 1) * m];
        let mut v: Vec<C> = (0..n).map(|k| c(row[k], row[k + n])).collect();
        for (prev, &lam) in vectors.iter().zip(values.iter()) {
            if (lam - d[idx]).abs() < 1e-7 {
                let mut dot = ZERO;
                for k in 0..n {
                    dot = dot.add(prev[k].cmul(v[k]));
                }
                for k in 0..n {
                    v[k] = v[k].sub(prev[k].mul(dot));
                }
            }
        }
        let norm: f64 = v.iter().map(|x| x.norm2()).sum::<f64>().sqrt();
        if norm > 0.5 {
            for x in v.iter_mut() {
                *x = x.scale(1.0 / norm);
            }
            values.push(d[idx]);
            vectors.push(v);
        }
    }
    (values, vectors)
}
