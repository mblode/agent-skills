"""Diamond optics from first principles.

Inputs: carbon (Z=6) and the diamond crystal structure. Nothing optical is
fitted. Steps:
  1. Plane-wave PAW DFT (PBE) ground state of the two-atom diamond cell.
  2. Non-self-consistent band structure on a dense k-mesh.
  3. Linear-response dielectric function eps(omega) in RPA and TDDFT-ALDA,
     with and without local-field effects (response cutoff ECUT eV).
  4. Refractive index n(lambda) = Re sqrt(eps(omega)) across the visible.

Usage (Python 3.12 has the apt GPAW build):
  mpirun -np 4 python3.12 -s dft_diamond.py K ECUT   # defaults 16 200

Local fields need ECUT near 200 eV: at 80 eV the RPA eps_inf is still 5.77
against a converged 5.48. Outputs out/eps_k{K}_ecut{ECUT}_{RPA,ALDA}.csv,
which analyze.py reads.
"""

import json
import sys
from pathlib import Path

import numpy as np
from ase.build import bulk
from ase.parallel import paropen, world
from gpaw import GPAW, PW
from gpaw.response.df import DielectricFunction

A_EXP = 3.567  # experimental lattice constant, angstrom (room temperature)
K = int(sys.argv[1]) if len(sys.argv) > 1 else 16
ECUT = int(sys.argv[2]) if len(sys.argv) > 2 else 200
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

# 1. Ground state: just carbon atoms on the diamond lattice.
atoms = bulk("C", "diamond", a=A_EXP)
gs_file = OUT / "gs.gpw"
if not gs_file.exists():
    calc = GPAW(mode=PW(600), xc="PBE",
                kpts={"size": (8, 8, 8), "gamma": True},
                txt=str(OUT / "gs.txt"))
    atoms.calc = calc
    atoms.get_potential_energy()
    calc.write(str(gs_file))

# 2. Dense k-mesh, many empty bands for the optical transitions.
es_file = OUT / f"es_k{K}.gpw"
if not es_file.exists():
    calc = GPAW(str(gs_file)).fixed_density(
        kpts={"size": (K, K, K), "gamma": True},
        nbands=48, convergence={"bands": 40},
        txt=str(OUT / f"es_k{K}.txt"))
    calc.write(str(es_file), "all")

# 3. Dielectric function, 0 to 40 eV on a nonlinear grid.
df = DielectricFunction(str(es_file),
                        frequencies={"type": "nonlinear", "domega0": 0.01,
                                     "omegamax": 40.0},
                        eta=0.05, ecut=ECUT,
                        txt=str(OUT / f"df_k{K}_ecut{ECUT}.txt"))
res = {"k_mesh": K, "ecut_eV": ECUT}
lam = np.arange(380, 781, 5)  # nm
hw = 1239.841984 / lam  # photon energy, eV
for xc in ("RPA", "ALDA"):
    eps0_nlfc, eps0_lfc = df.get_macroscopic_dielectric_constant(xc=xc)
    eps_file = OUT / f"eps_k{K}_ecut{ECUT}_{xc}.csv"
    df.get_dielectric_function(xc=xc, filename=str(eps_file))
    # 4. Refractive index across the visible from the computed eps(omega).
    if world.rank == 0:
        w, e1n, e2n, e1l, e2l = np.loadtxt(eps_file, delimiter=",").T
        n_lfc = np.sqrt(np.interp(hw, w, e1l) + 1j * np.interp(hw, w, e2l))
        res[xc] = {
            "eps_inf_no_local_fields": float(np.real(eps0_nlfc)),
            "eps_inf_local_fields": float(np.real(eps0_lfc)),
            "n_589nm_local_fields": float(np.interp(589.3, lam, n_lfc.real)),
        }
if world.rank == 0:
    with paropen(OUT / f"n_k{K}_ecut{ECUT}.json", "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
