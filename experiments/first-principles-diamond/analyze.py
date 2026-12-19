"""Compare diamond's first-principles refractive index with experiment.

Reads the GPAW dielectric functions (k-mesh 16^3, local-field cutoff 200 eV),
writes out/summary.json, out/n_final.json (the table the renderers use) and
out/optics.png.
"""

import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).parent / "out"
lam = np.arange(380.0, 781.0, 5.0)
hw = 1239.841984 / lam


def sellmeier(lam_nm):
    """Experimental diamond index (Peter 1923, via refractiveindex.info)."""
    l2 = (np.asarray(lam_nm) / 1000.0) ** 2
    return np.sqrt(1 + 0.3306 * l2 / (l2 - 0.1750 ** 2)
                   + 4.3356 * l2 / (l2 - 0.1060 ** 2))


def index(csv, local_fields=True):
    e = np.loadtxt(OUT / csv, delimiter=",")
    c = (3, 4) if local_fields else (1, 2)
    eps = np.interp(hw, e[:, 0], e[:, c[0]]) + 1j * np.interp(hw, e[:, 0], e[:, c[1]])
    return np.sqrt(eps).real, e


levels = {
    "RPA, no local fields": index("eps_k16_ecut200_RPA.csv", False)[0],
    "RPA, local fields": index("eps_k16_ecut200_RPA.csv")[0],
    "TDDFT-ALDA, local fields": index("eps_k16_ecut200_ALDA.csv")[0],
    "experiment (Sellmeier)": sellmeier(lam),
}


def at(nm, n):
    return float(np.interp(nm, lam, n))


summary = {name: {"n_589nm": round(at(589.3, n), 4),
                  "dispersion_BG": round(at(430.8, n) - at(686.7, n), 4),
                  "critical_angle_deg": round(float(np.degrees(np.arcsin(1 / at(589.3, n)))), 2)}
           for name, n in levels.items()}
(OUT / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))

final = levels["TDDFT-ALDA, local fields"]
(OUT / "n_final.json").write_text(json.dumps(
    {"source": "GPAW PBE + TDDFT-ALDA, k 16^3, ecut 200 eV, local fields",
     "lambda_nm": lam.tolist(), "n_lfc": final.tolist()}, indent=1))

_, eps = index("eps_k16_ecut200_ALDA.csv")
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.3))
ax[0].plot(eps[:, 0], eps[:, 4], label="Im ε (absorption)")
ax[0].plot(eps[:, 0], eps[:, 3], label="Re ε")
ax[0].axvspan(1.59, 3.26, color="gold", alpha=0.3, label="visible light")
ax[0].axhline(0, color="k", lw=0.5)
ax[0].set_xlim(0, 30)
ax[0].set_xlabel("photon energy (eV)")
ax[0].set_title("Diamond dielectric function, computed from carbon atoms")
ax[0].legend()
styles = ["C0:", "C2-.", "C3--", "k-"]
for (name, n), st in zip(levels.items(), styles):
    ax[1].plot(lam, n, st, lw=2 if name.startswith(("TDDFT", "exp")) else 1.3, label=name)
ax[1].set_xlabel("wavelength (nm)")
ax[1].set_ylabel("refractive index n")
ax[1].set_title("Refractive index across the visible")
ax[1].legend(fontsize=8.5)
fig.tight_layout()
fig.savefig(OUT / "optics.png", dpi=130)
