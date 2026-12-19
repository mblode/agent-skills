// SPDX-License-Identifier: Apache-2.0

//! Radix-2 fast Fourier transform in one and three dimensions.
//!
//! Forward computes F[m] = sum_j f[j] e^(-2 pi i j m / n); inverse uses the
//! opposite sign. Neither divides by n: callers scale where physics needs it.

use crate::complex::{C, cis};

pub fn fft1(a: &mut [C], inverse: bool) {
    let n = a.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j |= bit;
        if i < j {
            a.swap(i, j);
        }
    }
    let sign = if inverse { 1.0 } else { -1.0 };
    let mut len = 2;
    while len <= n {
        let half = len / 2;
        let twiddles: Vec<C> = (0..half)
            .map(|k| cis(sign * 2.0 * core::f64::consts::PI * k as f64 / len as f64))
            .collect();
        let mut start = 0;
        while start < n {
            for k in 0..half {
                let u = a[start + k];
                let t = a[start + k + half].mul(twiddles[k]);
                a[start + k] = u.add(t);
                a[start + k + half] = u.sub(t);
            }
            start += len;
        }
        len <<= 1;
    }
}

/// In-place transform of an n*n*n array laid out as data[(i * n + j) * n + l].
pub fn fft3(data: &mut [C], n: usize, inverse: bool) {
    let mut line = vec![data[0]; n];
    for axis in 0..3 {
        let stride = match axis {
            0 => n * n,
            1 => n,
            _ => 1,
        };
        for a in 0..n {
            for b in 0..n {
                let base = match axis {
                    0 => a * n + b,
                    1 => a * n * n + b,
                    _ => (a * n + b) * n,
                };
                for k in 0..n {
                    line[k] = data[base + k * stride];
                }
                fft1(&mut line, inverse);
                for k in 0..n {
                    data[base + k * stride] = line[k];
                }
            }
        }
    }
}
