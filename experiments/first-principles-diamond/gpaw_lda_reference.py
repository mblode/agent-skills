"""GPAW reference at the same level as the Rattle code: LDA, k 16^3, local-field cutoff 200 eV.

Usage: mpirun -np 4 python3.12 -s gpaw_lda_reference.py
"""
from pathlib import Path

from ase.build import bulk
from gpaw import GPAW, PW
from gpaw.response.df import DielectricFunction

out = Path(__file__).parent / "out" / "gpaw_lda"
out.mkdir(parents=True, exist_ok=True)
atoms = bulk("C", "diamond", a=3.567)
atoms.calc = GPAW(mode=PW(600), xc="LDA", kpts={"size": (8, 8, 8), "gamma": True},
                  txt=str(out / "gs.txt"))
atoms.get_potential_energy()
atoms.calc.write(str(out / "gs.gpw"))
calc = GPAW(str(out / "gs.gpw")).fixed_density(
    kpts={"size": (16, 16, 16), "gamma": True}, nbands=48,
    convergence={"bands": 40}, txt=str(out / "es.txt"))
calc.write(str(out / "es.gpw"), "all")
df = DielectricFunction(str(out / "es.gpw"), frequencies={"type": "nonlinear", "domega0": 0.01,
                        "omegamax": 40.0}, eta=0.05, ecut=200, txt=str(out / "df.txt"))
for xc in ("RPA", "ALDA"):
    nlfc, lfc = df.get_macroscopic_dielectric_constant(xc=xc)
    print(f"GPAW LDA {xc}: eps_inf no local fields {nlfc:.4f}, local fields {lfc:.4f}")
