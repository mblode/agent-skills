// SPDX-License-Identifier: Apache-2.0

//! Complex numbers, because there is no library to take them from.

#[derive(Clone, Copy)]
pub struct C {
    pub re: f64,
    pub im: f64,
}

pub const ZERO: C = C { re: 0.0, im: 0.0 };

pub fn c(re: f64, im: f64) -> C {
    C { re, im }
}

/// e^(i theta)
pub fn cis(theta: f64) -> C {
    c(theta.cos(), theta.sin())
}

impl C {
    pub fn add(self, o: C) -> C {
        c(self.re + o.re, self.im + o.im)
    }
    pub fn sub(self, o: C) -> C {
        c(self.re - o.re, self.im - o.im)
    }
    pub fn mul(self, o: C) -> C {
        c(self.re * o.re - self.im * o.im, self.re * o.im + self.im * o.re)
    }
    /// conj(self) * o, the building block of every inner product.
    pub fn cmul(self, o: C) -> C {
        c(self.re * o.re + self.im * o.im, self.re * o.im - self.im * o.re)
    }
    pub fn scale(self, s: f64) -> C {
        c(self.re * s, self.im * s)
    }
    pub fn conj(self) -> C {
        c(self.re, -self.im)
    }
    pub fn norm2(self) -> f64 {
        self.re * self.re + self.im * self.im
    }
    pub fn div(self, o: C) -> C {
        let d = o.norm2();
        c((self.re * o.re + self.im * o.im) / d, (self.im * o.re - self.re * o.im) / d)
    }
}

/// Solve a dense complex system in place by Gauss-Jordan elimination with
/// partial pivoting: returns the inverse of the n by n row-major matrix.
pub fn inverse(m: &[C], n: usize) -> Vec<C> {
    let mut a = m.to_vec();
    let mut inv = vec![ZERO; n * n];
    for i in 0..n {
        inv[i * n + i] = c(1.0, 0.0);
    }
    for col in 0..n {
        let mut pivot = col;
        for r in col + 1..n {
            if a[r * n + col].norm2() > a[pivot * n + col].norm2() {
                pivot = r;
            }
        }
        if pivot != col {
            for k in 0..n {
                a.swap(col * n + k, pivot * n + k);
                inv.swap(col * n + k, pivot * n + k);
            }
        }
        let p = c(1.0, 0.0).div(a[col * n + col]);
        for k in 0..n {
            a[col * n + k] = a[col * n + k].mul(p);
            inv[col * n + k] = inv[col * n + k].mul(p);
        }
        for r in 0..n {
            if r != col {
                let f = a[r * n + col];
                if f.norm2() > 0.0 {
                    for k in 0..n {
                        a[r * n + k] = a[r * n + k].sub(f.mul(a[col * n + k]));
                        inv[r * n + k] = inv[r * n + k].sub(f.mul(inv[col * n + k]));
                    }
                }
            }
        }
    }
    inv
}
