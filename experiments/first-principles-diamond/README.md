# A diamond from first principles

Two carbon atoms on the diamond lattice go in. A picture of a round brilliant cut comes out. Nothing optical is typed in: the refractive index, its dispersion (the "fire"), the critical angle and the absorption edge are computed from quantum mechanics, then used by a spectral path tracer.

![Diamond rendered from atoms, from measured data, and as glass](out/comparison.png)

Left: n(λ) computed from carbon atoms (GPAW, TDDFT-ALDA with local fields). Middle: n(λ) from the measured Sellmeier fit. Right: the same cut in glass (n = 1.52), which leaks light out of the pavilion and loses its fire. The left and middle stones are hard to tell apart, which is the point.

## The pipeline

1. **Electrons.** Plane-wave Kohn-Sham density functional theory for the two-atom cell: an ab initio pseudopotential, LDA exchange-correlation, a self-consistent density.
2. **Response.** Linear response gives the dielectric function ε(ω) from transitions between valence and conduction bands, in three levels of theory: independent particles (no local fields), RPA with local fields, and TDDFT-ALDA with local fields.
3. **Index.** n(λ) = Re √ε(ω) across the visible.
4. **Light.** A spectral path tracer (380 to 780 nm) follows rays through a Tolkowsky round brilliant (57 facets plus girdle) with Fresnel reflection, Snell refraction and total internal reflection, under 6500 K blackbody studio lights. The CIE 1931 observer turns spectra into XYZ, then sRGB.

## Two implementations

| | `rattle/` | `dft_diamond.py` + `render.py` |
|---|---|---|
| Language | Rattle, Rust dialect (`#![dialect(Rust)]`) | Python |
| Dependencies | standard library only | GPAW, ASE, NumPy, Numba |
| DFT | written here: FFT, Hermitian eigensolver, GTH pseudopotential, Teter LDA, SCF | GPAW plane-wave PAW |
| Optics | written here: k·p velocity matrix elements, pair densities, RPA and ALDA kernels | GPAW `DielectricFunction` |
| Renderer | written here | written here |

`rattle/` is about 1,600 lines across eight modules: `fft.rs`, `eigen.rs` (Householder plus QL, by way of the real 2N embedding), `complex.rs`, `dft.rs`, `optics.rs`, `geometry.rs`, `light.rs`, `main.rs`. The GPAW run is the reference it is checked against.

```
diamond selftest                                  FFT, eigensolver, LDA checks
diamond atoms [ECUT_HA K_SCF K_OPTICS LFE_EV]     optics from atoms, defaults 20 4 12 200
diamond pipeline SIZE SAMPLES > stone.ppm         atoms to picture in one run
diamond render gpaw|experiment|glass SIZE SAMPLES > stone.ppm
```

## Results

**From-scratch code against GPAW**, same physics (LDA, k-mesh converged, response cutoff 200 eV):

| ε∞ | from scratch (k 12³) | GPAW LDA (k 16³) | difference |
|---|---|---|---|
| no local fields | 5.998 | 5.944 | +0.9% |
| RPA, local fields | 5.582 | 5.541 | +0.7% |
| TDDFT-ALDA, local fields | 5.842 | 5.803 | +0.7% |

The remaining gap is the pseudopotential (norm-conserving GTH, no p projector, against PAW) and the 20 Ha basis. Going from k 6³ to 12³ moves ε∞ by 0.03%. Self-tests: LDA energy and potential match libxc `LDA_XC_TETER93` to 8 digits, eigenvalues match LAPACK to 10, the FFT round-trips to 5e-16. SCF holds exactly 8.000000 electrons; the Γ direct gap is 5.61 eV (LDA literature: about 5.6).

**Refractive index**, GPAW PBE, k 16³, ecut 200 eV (`out/summary.json`):

| level of theory | n (589 nm) | dispersion (B to G line) | critical angle |
|---|---|---|---|
| no local fields | 2.475 | 0.0534 | 23.83° |
| RPA, local fields | 2.386 | 0.0479 | 24.78° |
| TDDFT-ALDA, local fields | **2.444** | 0.0515 | 24.15° |
| from scratch, ALDA (LDA) | 2.459 | 0.0519 | 24.00° |
| experiment (Sellmeier) | **2.417** | 0.0444 | 24.44° |

ALDA lands 1.1% above experiment. Dispersion is about 16% too high, because DFT puts the band gap too low (PBE 4.2 eV indirect against 5.5 measured), so the absorption edge sits closer to the visible and n climbs faster toward blue. A GW or hybrid-functional gap would fix most of that; it is the next step, not a fit.

![Optics](out/optics.png)

## Honest limits

- A perfect crystal at 0 K: no nitrogen (yellow), no vacancies (colour centres), no phonons, no strain birefringence.
- Geometry is the ideal cut, so the renderer uses bulk optics. Atoms fix the material, not the shape.
- Bulk ε(ω) is valid because the stone is about 10⁷ unit cells across; a nanodiamond would need its surface.

## Running it

```bash
# Reference: GPAW (apt gpaw 24.1, Python 3.12)
mpirun --allow-run-as-root -np 4 python3.12 -s dft_diamond.py 16 200
python3 analyze.py        # out/summary.json, out/n_final.json, out/optics.png
python3 render.py         # out/render_{dft,experiment,glass}.png

# Rattle program
rattle build --crate-name diamond rattle/src/main.rs ...   # see rattle/README in the toolchain
./rattle/rustc_check.sh                                    # cross-check with rustc, dialect line stripped
```

`rattle/gen_index.py` regenerates `rattle/src/index.rs` (the GPAW ALDA table used by `render gpaw`) from `out/eps_k16_ecut200_ALDA.csv`. Large wavefunction files (`*.gpw`) are not committed.

## Prior art

No end-to-end atoms-to-image pipeline appears in the literature; the pieces exist separately (DFT to Mitsuba for metals, Materials Project indices, gemstone renderers using measured data). See `research_notes/First principles rendering/prior_art.md`.
