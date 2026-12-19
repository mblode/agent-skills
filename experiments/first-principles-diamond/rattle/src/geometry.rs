// SPDX-License-Identifier: Apache-2.0

//! A Tolkowsky round brilliant as an intersection of half-spaces, and the two
//! ray queries a convex solid needs: where a ray enters, and where it leaves.

#[derive(Clone, Copy)]
pub struct V3 {
    pub x: f64,
    pub y: f64,
    pub z: f64,
}

pub fn v(x: f64, y: f64, z: f64) -> V3 {
    V3 { x, y, z }
}

impl V3 {
    pub fn add(self, o: V3) -> V3 {
        v(self.x + o.x, self.y + o.y, self.z + o.z)
    }
    pub fn scale(self, s: f64) -> V3 {
        v(self.x * s, self.y * s, self.z * s)
    }
    pub fn dot(self, o: V3) -> f64 {
        self.x * o.x + self.y * o.y + self.z * o.z
    }
    pub fn cross(self, o: V3) -> V3 {
        v(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)
    }
    pub fn unit(self) -> V3 {
        self.scale(1.0 / self.dot(self).sqrt())
    }
}

/// The half-space of points p with normal . p <= offset.
#[derive(Clone, Copy)]
pub struct Plane {
    pub normal: V3,
    pub offset: f64,
}

fn facet(theta_deg: f64, phi_deg: f64, point: V3, upward: bool) -> Plane {
    let (t, p) = (theta_deg.to_radians(), phi_deg.to_radians());
    let up = if upward { t.cos() } else { -t.cos() };
    let normal = v(t.sin() * p.cos(), t.sin() * p.sin(), up);
    Plane { normal, offset: normal.dot(point) }
}

fn rim(phi_deg: f64, z: f64) -> V3 {
    let p = phi_deg.to_radians();
    v(p.cos(), p.sin(), z)
}

/// 57 facets plus a 64-sided girdle, radius 1. Same proportions as render.py.
pub fn brilliant() -> Vec<Plane> {
    let g = 0.015;
    let table_r = 0.53;
    let (crown, star, upper) = (34.5, 21.7, 41.5);
    let (pav, lower) = (40.75, 42.0);
    let z_table = g + (1.0 - table_r) * f64::to_radians(crown).tan();
    let mut planes = vec![Plane { normal: v(0.0, 0.0, 1.0), offset: z_table }];
    for k in 0..8 {
        let a = 45.0 * k as f64;
        planes.push(facet(crown, a, rim(a, g), true));
        let s = (22.5 + a).to_radians();
        let star_point = v(table_r * s.cos() * 1.04, table_r * s.sin() * 1.04, z_table);
        planes.push(facet(star, 22.5 + a, star_point, true));
        planes.push(facet(pav, a, rim(a, -g), false));
    }
    for k in 0..16 {
        let a = 11.25 + 22.5 * k as f64;
        planes.push(facet(upper, a, rim(a, g), true));
        planes.push(facet(lower, a, rim(a, -g), false));
    }
    for k in 0..64 {
        let p = (360.0 * k as f64 / 64.0).to_radians();
        planes.push(Plane { normal: v(p.cos(), p.sin(), 0.0), offset: 1.0 });
    }
    planes
}

/// Distance to the surface and the facet hit, for a ray starting outside.
pub fn enter(o: V3, d: V3, planes: &[Plane]) -> Option<(f64, usize)> {
    let (mut t0, mut t1, mut hit) = (f64::NEG_INFINITY, f64::INFINITY, None);
    for (i, pl) in planes.iter().enumerate() {
        let dn = pl.normal.dot(d);
        let gap = pl.offset - pl.normal.dot(o);
        if dn.abs() < 1e-12 {
            if gap < 0.0 {
                return None;
            }
            continue;
        }
        let t = gap / dn;
        if dn < 0.0 {
            if t > t0 {
                t0 = t;
                hit = Some(i);
            }
        } else if t < t1 {
            t1 = t;
        }
    }
    match hit {
        Some(i) if t0 < t1 && t0 > 1e-9 => Some((t0, i)),
        _ => None,
    }
}

/// Distance to the surface and the facet hit, for a ray starting inside.
pub fn leave(o: V3, d: V3, planes: &[Plane]) -> (f64, usize) {
    let (mut best, mut hit) = (f64::INFINITY, 0);
    for (i, pl) in planes.iter().enumerate() {
        let dn = pl.normal.dot(d);
        if dn > 1e-12 {
            let t = (pl.offset - pl.normal.dot(o)) / dn;
            if t < best {
                best = t;
                hit = i;
            }
        }
    }
    (best, hit)
}
