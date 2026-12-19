"""Spectral path tracer for a round brilliant diamond.

No material model is tuned by hand. Each path carries one wavelength. At every
facet the path reflects or refracts with the unpolarized Fresnel probability
for the index n(lambda), refracting by Snell's law and reflecting totally when
the angle exceeds the critical angle. Radiance comes from a studio environment
lit by 6500 K blackbody sources, and spectra become colour through the CIE 1931
colour-matching functions (multi-lobe fit of Wyman, Sloan and Shirley, 2013).

The only material input is n(lambda): from the DFT run (dft_diamond.py), from
the experimental Sellmeier fit for comparison, or a constant for glass.

Usage: python render.py out/n_k24.json   (needs numpy, numba, pillow)
"""

import json
import math
import sys
from pathlib import Path

import numba as nb
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE / "out"
LAM0, LAM1 = 380.0, 780.0

# ---------------------------------------------------------------- geometry


def brilliant_planes():
    """Half-spaces n.x <= h for a Tolkowsky round brilliant, radius 1."""
    g = 0.015  # half girdle thickness
    table_r = 0.53  # table is 53 percent of the diameter
    crown, star, upper = 34.5, 21.7, 41.5  # facet angles, degrees
    pav, lower = 40.75, 42.0
    planes = []

    def add(theta, phi, point, up=True):
        t, p = math.radians(theta), math.radians(phi)
        n = np.array([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p),
                      math.cos(t) if up else -math.cos(t)])
        planes.append((*n, float(n @ np.asarray(point))))

    def rim(phi, z):
        p = math.radians(phi)
        return (math.cos(p), math.sin(p), z)

    z_table = g + (1 - table_r) * math.tan(math.radians(crown))
    planes.append((0.0, 0.0, 1.0, z_table))  # table
    for k in range(8):
        add(crown, 45 * k, rim(45 * k, g))  # bezel (kite) facets
        ps = 22.5 + 45 * k
        add(star, ps, (table_r * math.cos(math.radians(ps)) * 1.04,
                       table_r * math.sin(math.radians(ps)) * 1.04, z_table))
        add(pav, 45 * k, rim(45 * k, -g), up=False)  # pavilion mains
    for k in range(16):
        pu = 11.25 + 22.5 * k
        add(upper, pu, rim(pu, g))  # upper girdle facets
        add(lower, pu, rim(pu, -g), up=False)  # lower girdle facets
    for k in range(64):  # girdle, nearly cylindrical
        p = math.radians(360 * k / 64)
        planes.append((math.cos(p), math.sin(p), 0.0, 1.0))
    return np.array(planes)


# ---------------------------------------------------------------- colour


@nb.njit(cache=True)
def _g(x, mu, s1, s2):
    s = s1 if x < mu else s2
    t = (x - mu) / s
    return math.exp(-0.5 * t * t)


@nb.njit(cache=True)
def cie_xyz(lam):
    x = (1.056 * _g(lam, 599.8, 37.9, 31.0) + 0.362 * _g(lam, 442.0, 16.0, 26.7)
         - 0.065 * _g(lam, 501.1, 20.4, 26.2))
    y = 0.821 * _g(lam, 568.8, 46.9, 40.5) + 0.286 * _g(lam, 530.9, 16.3, 31.1)
    z = 1.217 * _g(lam, 437.0, 11.8, 36.0) + 0.681 * _g(lam, 459.0, 26.0, 13.8)
    return x, y, z


@nb.njit(cache=True)
def planck(lam_nm, temp):
    lam = lam_nm * 1e-9
    return 1.0 / (lam ** 5 * (math.exp(1.438777e-2 / (lam * temp)) - 1.0))


# ---------------------------------------------------------------- lighting


@nb.njit(cache=True)
def environment(dx, dy, dz, cam_dir, lights):
    """Studio: dark room, small softboxes, black camera/photographer."""
    # Photographer and camera block the sky around the viewing direction.
    if -(dx * cam_dir[0] + dy * cam_dir[1] + dz * cam_dir[2]) > math.cos(0.20):
        return 0.0
    r = 0.004 + 0.012 * max(dz, 0.0)  # dark room, faint ceiling
    for i in range(lights.shape[0]):
        c = dx * lights[i, 0] + dy * lights[i, 1] + dz * lights[i, 2]
        if c > lights[i, 3]:
            r += lights[i, 4]
    return r


def make_lights(seed=3):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(14):  # small bright sources: these make the fire
        el = math.radians(rng.uniform(25, 80))
        az = rng.uniform(0, 2 * math.pi)
        out.append((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az),
                    math.sin(el), math.cos(math.radians(rng.uniform(1.5, 3.5))),
                    rng.uniform(6, 14)))
    for az in np.linspace(0, 2 * math.pi, 4, endpoint=False) + 0.4:
        el = math.radians(55)  # broad softboxes for brilliance
        out.append((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az),
                    math.sin(el), math.cos(math.radians(14)), 0.9))
    return np.array(out)


# ---------------------------------------------------------------- tracing


@nb.njit(cache=True)
def hit_convex(o, d, P):
    """Entry distance and entry plane for a ray outside the convex solid."""
    t0, t1, idx = -1e30, 1e30, -1
    for i in range(P.shape[0]):
        dn = P[i, 0] * d[0] + P[i, 1] * d[1] + P[i, 2] * d[2]
        on = P[i, 0] * o[0] + P[i, 1] * o[1] + P[i, 2] * o[2]
        if abs(dn) < 1e-12:
            if on > P[i, 3]:
                return -1.0, -1
            continue
        t = (P[i, 3] - on) / dn
        if dn < 0:
            if t > t0:
                t0, idx = t, i
        elif t < t1:
            t1 = t
    if t0 < t1 and t0 > 1e-9:
        return t0, idx
    return -1.0, -1


@nb.njit(cache=True)
def exit_convex(o, d, P):
    tmin, idx = 1e30, -1
    for i in range(P.shape[0]):
        dn = P[i, 0] * d[0] + P[i, 1] * d[1] + P[i, 2] * d[2]
        if dn > 1e-12:
            t = (P[i, 3] - (P[i, 0] * o[0] + P[i, 1] * o[1] + P[i, 2] * o[2])) / dn
            if t < tmin:
                tmin, idx = t, i
    return tmin, idx


@nb.njit(cache=True)
def fresnel(cosi, eta):
    """Unpolarized reflectance going from index 1 into relative index eta."""
    sin2t = (1.0 - cosi * cosi) / (eta * eta)
    if sin2t >= 1.0:
        return 1.0, 0.0
    cost = math.sqrt(1.0 - sin2t)
    rs = (cosi - eta * cost) / (cosi + eta * cost)
    rp = (eta * cosi - cost) / (eta * cosi + cost)
    return 0.5 * (rs * rs + rp * rp), cost


@nb.njit(cache=True)
def trace(o, d, lam, P, lam_tab, n_tab, cam_dir, lights):
    n = np.interp(lam, lam_tab, n_tab)
    t, i = hit_convex(o, d, P)
    if i < 0:
        return environment(d[0], d[1], d[2], cam_dir, lights)
    inside = False
    for _ in range(64):
        o = o + t * d
        nx, ny, nz = P[i, 0], P[i, 1], P[i, 2]
        if inside:  # surface normal points out; flip to face the ray
            nx, ny, nz = -nx, -ny, -nz
            eta = 1.0 / n
        else:
            eta = n
        cosi = -(d[0] * nx + d[1] * ny + d[2] * nz)
        R, cost = fresnel(cosi, eta)
        if np.random.random() < R:  # reflect
            d = d + 2.0 * cosi * np.array([nx, ny, nz])
        else:  # refract
            k = 1.0 / eta
            d = k * d + (k * cosi - cost) * np.array([nx, ny, nz])
            inside = not inside
        d = d / math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
        if not inside:
            return environment(d[0], d[1], d[2], cam_dir, lights)
        t, i = exit_convex(o, d, P)
    return 0.0


@nb.njit(parallel=True, cache=True)
def render(W, H, spp, cam, fwd, right, up, fov, P, lam_tab, n_tab, lights,
           temp, seed):
    img = np.zeros((H, W, 3))
    norm = 0.0  # Y of the illuminant, so a white light of 1 has Y = 1
    for j in range(400):
        lam = LAM0 + (j + 0.5)
        norm += planck(lam, temp) * cie_xyz(lam)[1]
    norm /= 400.0
    tan_f = math.tan(0.5 * fov)
    for y in nb.prange(H):
        np.random.seed(seed + y)
        for x in range(W):
            X = Y = Z = 0.0
            for s in range(spp):
                u = (2.0 * (x + np.random.random()) / W - 1.0) * tan_f
                v = (1.0 - 2.0 * (y + np.random.random()) / H) * tan_f
                d = fwd + u * right + v * up
                d = d / math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
                lam = LAM0 + (LAM1 - LAM0) * (s + np.random.random()) / spp
                L = trace(cam.copy(), d, lam, P, lam_tab, n_tab, fwd, lights)
                L *= planck(lam, temp) / norm
                cx, cy, cz = cie_xyz(lam)
                X += L * cx
                Y += L * cy
                Z += L * cz
            img[y, x, 0] = X / spp
            img[y, x, 1] = Y / spp
            img[y, x, 2] = Z / spp
    return img


def to_srgb(xyz, exposure):
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415],
                  [0.0557, -0.2040, 1.0570]])
    rgb = np.clip(xyz @ M.T * exposure, 0, None)
    rgb = rgb / (1.0 + rgb / 6.0)  # gentle highlight roll-off
    rgb = np.where(rgb <= 0.0031308, 12.92 * rgb,
                   1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    return (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)


def sellmeier_diamond(lam_nm):
    """Experimental diamond index (Peter 1923, via refractiveindex.info)."""
    l2 = (lam_nm / 1000.0) ** 2
    return np.sqrt(1 + 0.3306 * l2 / (l2 - 0.1750 ** 2)
                   + 4.3356 * l2 / (l2 - 0.1060 ** 2))


def main(n_json, size=640, spp=256, tilt=28.0):
    res = json.loads(Path(n_json).read_text())
    lam = np.array(res["lambda_nm"], float)
    variants = {
        "dft": np.array(res["n_lfc"], float),
        "experiment": sellmeier_diamond(lam),
        "glass": np.full_like(lam, 1.52),
    }
    el = math.radians(90 - tilt)
    cam = np.array([0.0, -math.cos(el), math.sin(el)]) * 7.0
    fwd = -cam / np.linalg.norm(cam)
    right = np.cross(fwd, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    P, lights = brilliant_planes(), make_lights()
    for name, n in variants.items():
        xyz = render(size, size, spp, cam, fwd, right, up, math.radians(19),
                     P, lam, n, lights, 6500.0, 7)
        np.save(OUT / f"render_{name}.npy", xyz)
        Image.fromarray(to_srgb(xyz, 1.0)).save(OUT / f"render_{name}.png")
        print(name, "done")


if __name__ == "__main__":
    main(sys.argv[1], *[int(a) for a in sys.argv[2:4]])
