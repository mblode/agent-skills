// SPDX-License-Identifier: Apache-2.0

//! Physics of the light: Fresnel and Snell at each facet, blackbody sources,
//! and the CIE 1931 observer that turns a spectrum into a colour.

use crate::geometry::{V3, v};

/// Unpolarized Fresnel reflectance entering relative index eta at incidence
/// cosine cos_i, and the cosine of the refracted ray. Total internal
/// reflection returns a reflectance of exactly 1.
pub fn fresnel(cos_i: f64, eta: f64) -> (f64, f64) {
    let sin2_t = (1.0 - cos_i * cos_i) / (eta * eta);
    if sin2_t >= 1.0 {
        return (1.0, 0.0);
    }
    let cos_t = (1.0 - sin2_t).sqrt();
    let rs = (cos_i - eta * cos_t) / (cos_i + eta * cos_t);
    let rp = (eta * cos_i - cos_t) / (eta * cos_i + cos_t);
    (0.5 * (rs * rs + rp * rp), cos_t)
}

/// Mirror direction about the normal n, which faces the incoming ray d.
pub fn reflect(d: V3, n: V3, cos_i: f64) -> V3 {
    d.add(n.scale(2.0 * cos_i))
}

/// Snell's law: the refracted direction.
pub fn refract(d: V3, n: V3, cos_i: f64, cos_t: f64, eta: f64) -> V3 {
    let k = 1.0 / eta;
    d.scale(k).add(n.scale(k * cos_i - cos_t))
}

/// Planck's law, unnormalized, for a wavelength in nanometres.
pub fn planck(lam_nm: f64, kelvin: f64) -> f64 {
    let lam = lam_nm * 1e-9;
    1.0 / (lam.powi(5) * ((1.438777e-2 / (lam * kelvin)).exp() - 1.0))
}

fn lobe(x: f64, mu: f64, below: f64, above: f64) -> f64 {
    let s = if x < mu { below } else { above };
    let t = (x - mu) / s;
    (-0.5 * t * t).exp()
}

/// CIE 1931 2-degree observer, multi-lobe fit of Wyman, Sloan and Shirley (2013).
pub fn observer(lam: f64) -> V3 {
    let x = 1.056 * lobe(lam, 599.8, 37.9, 31.0) + 0.362 * lobe(lam, 442.0, 16.0, 26.7)
        - 0.065 * lobe(lam, 501.1, 20.4, 26.2);
    let y = 0.821 * lobe(lam, 568.8, 46.9, 40.5) + 0.286 * lobe(lam, 530.9, 16.3, 31.1);
    let z = 1.217 * lobe(lam, 437.0, 11.8, 36.0) + 0.681 * lobe(lam, 459.0, 26.0, 13.8);
    v(x, y, z)
}

/// A disc of light in the sky: direction, cosine of its radius, strength.
#[derive(Clone, Copy)]
pub struct Lamp {
    pub toward: V3,
    pub cos_radius: f64,
    pub power: f64,
}

/// A small fixed generator, so every run and every port draws the same numbers.
pub struct Dice {
    state: u64,
}

impl Dice {
    pub fn new(seed: u64) -> Dice {
        Dice { state: seed.wrapping_mul(0x9E3779B97F4A7C15) | 1 }
    }
    pub fn next(&mut self) -> f64 {
        self.state ^= self.state << 13;
        self.state ^= self.state >> 7;
        self.state ^= self.state << 17;
        (self.state >> 11) as f64 / (1u64 << 53) as f64
    }
}

/// The studio: 14 small lamps that make the fire, 4 broad softboxes for
/// brilliance, a dark room, and the black camera above the stone.
pub fn studio() -> Vec<Lamp> {
    let mut dice = Dice::new(3);
    let mut lamps = Vec::new();
    for _ in 0..14 {
        let el = (25.0 + 55.0 * dice.next()).to_radians();
        let az = 2.0 * core::f64::consts::PI * dice.next();
        let radius = (1.5 + 2.0 * dice.next()).to_radians();
        let power = 6.0 + 8.0 * dice.next();
        let toward = v(el.cos() * az.cos(), el.cos() * az.sin(), el.sin());
        lamps.push(Lamp { toward, cos_radius: radius.cos(), power });
    }
    for k in 0..4 {
        let az = 0.4 + core::f64::consts::FRAC_PI_2 * k as f64;
        let el = 55f64.to_radians();
        let toward = v(el.cos() * az.cos(), el.cos() * az.sin(), el.sin());
        lamps.push(Lamp { toward, cos_radius: 14f64.to_radians().cos(), power: 0.9 });
    }
    lamps
}

pub fn sky(d: V3, camera_ahead: V3, lamps: &[Lamp]) -> f64 {
    if -d.dot(camera_ahead) > 0.2f64.cos() {
        return 0.0; // the camera and photographer
    }
    let mut r = 0.004 + 0.012 * d.z.max(0.0);
    for lamp in lamps {
        if d.dot(lamp.toward) > lamp.cos_radius {
            r += lamp.power;
        }
    }
    r
}
