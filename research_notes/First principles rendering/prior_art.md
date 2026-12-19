# Prior art: first-principles rendering

Research date: 2026-12-19. Scope: rendering where material appearance is derived from atoms / quantum mechanics, or from cellular / molecular / micro structure, rather than from artist-tuned BRDF parameters. Extended scope (added mid-task): an "atom-accurate pencil that burns perfectly", i.e. reactive MD, MD size records, pencil atom counts, multiscale combustion, and flame rendering from chemistry.

## Verification legend

- **[V]** checked this session against the primary source (full text, PDF, or official data file).
- **[S]** checked against an abstract, publisher record, press release, or search snippet; the detail is plausible but the full text was not read.
- **[U]** unverified: from background knowledge or an inference of mine. Check before citing.
- **[calc]** my own arithmetic, shown so it can be redone.

---

## 1. Ab initio dielectric functions fed into renderers

### 1.1 Prandini, Rignanese, Marzari (2019): "Photorealistic modelling of metals from first principles" [V]

- npj Computational Materials 5, 129 (2019). DOI 10.1038/s41524-019-0266-0. Open access: https://www.nature.com/articles/s41524-019-0266-0 ; arXiv https://arxiv.org/abs/1906.06942
- Industrial partner: Varinor SA (Swiss jewellery refiner). MARVEL story: https://www.nccr-marvel.ch/highlights/metals-colors-success-story [S]
- Thesis: G. Prandini, "Predicting the reflectivity and colour of metals from first principles", EPFL thesis 9314 (2019): https://infoscience.epfl.ch/record/265584 [S]
- **Computed from first principles** (read from the paper's Methods):
  - Kohn-Sham band structure: DFT, PBE (GGA), Quantum ESPRESSO, ONCV norm-conserving pseudopotentials (SG15, PseudoDojo), scalar-relativistic, no spin polarisation.
  - Dielectric function in the independent-particle approximation (IPA), split into a Drude intraband term (plasma frequency computed from the Fermi surface) and an interband term, via Shirley interpolation in the SIMPLE code (64x64x64 interpolated k-grid for most metals, 80x80x80 for Al).
  - Reflectivity from Fresnel at normal incidence, then CIE colour (CIELAB) and photorealistic images with the **Mitsuba** renderer.
  - Automated as an AiiDA "ColourWorkflow": crystal structure in, reflectivity and colour out.
  - Alloys: ordered intermetallics in the primitive cell; disordered solid solutions with special quasi-random structures (SQS) supercells; two-phase alloys via the Bruggeman effective-medium formula (a homogenisation step).
- **Still approximated / empirical**:
  - Empirical broadenings: interband eta and intraband gamma both set to 0.1 eV (eta = 0.2 eV for Al). These control damping and are not computed.
  - No excitonic effects and no local-field effects (IPA).
  - PBE puts noble-metal d bands at the wrong energy, so the reflectivity edge of Au, Ag and their alloys is shifted to longer wavelengths; CIELAB brightness tends to be overestimated. The paper notes GW would be needed to fix this (and that G0W0 barely changes Au).
  - Defects (vacancies, dislocations) and "any type of surface effects" are explicitly neglected; the target is "intrinsic bulk colours". Roughness and oxide layers therefore fall outside the model (my reading, not a separate statement in the paper).
- Validation: elemental metals; purple AuAl2, bluish AuGa2, yellow PtAl2 rendered and compared with real samples; Au-Ag-Cu trends.
- Companion code paper: Prandini, Galante, Marzari, Umari, "SIMPLE code", Computer Physics Communications 240 (2019). [S]

### 1.2 Tomczak, Pourovskii, Vaugier, Georges, Biermann (2013): pigment colours from first principles [S]

- "Rare-earth vs. heavy metal pigments and their colors from first principles", PNAS 110(3), 904-907 (2013). DOI 10.1073/pnas.1215066110. arXiv https://arxiv.org/abs/1301.0630 ; PMC https://pmc.ncbi.nlm.nih.gov/articles/PMC3549075
- Computed: optical absorption of CeSF (rare-earth red) and HgS (vermilion) from atomic positions using many-body methods (DFT plus dynamical mean-field style treatment for the Ce 4f states [U on the exact method mix]), then a **mesoscale model** for film thickness, pigment concentration and grain size to get perceived colour.
- Approximated: the mesoscale (powder / paint layer) model; the paper itself notes standard DFT and even GW handle localized 4f states poorly.
- Relevance: the clearest "atoms -> absorption -> pigment layer -> colour" chain for a non-metal. No 3D render.

### 1.3 Gemstone colour from first principles (Cr3+ in ruby vs emerald) [S]

- Several ab initio cluster / periodic studies explain why Cr3+ is red in ruby and green in emerald (internal electric field, low-symmetry crystal field). Example: PRB 87, 205113 (2013): https://link.aps.org/accepted/10.1103/PhysRevB.87.205113 ; arXiv 0805.3186 (MgAl2O4:Cr3+ vs emerald): https://arxiv.org/pdf/0805.3186
- A 2022 Optical Materials: X paper computed emerald CIE colour coordinates from non-empirical spectra (discrete variational method): https://doaj.org/article/85ee79a1bfb8491ca9e89a5899405e09
- Sources disagree on the dominant mechanism. None of these feed a renderer.

### 1.4 Relativistic effects and the colour of gold [S]

- Glantschnig and Draxl, "Relativistic effects in the linear optical properties of Au, Pt, Pb, and W", New J. Phys. 12, 103048 (2010). DOI 10.1088/1367-2630/12/10/103048.
- Ambrosch-Draxl and Sofo, FLAPW linear optics (arXiv cond-mat/0402523): scalar-relativistic effects matter far more than spin-orbit for Au optics. https://arxiv.org/abs/cond-mat/0402523

### 1.5 Dyes and molecules: TD-DFT colour prediction [S]

- Jacquemin and co-workers benchmark TD-DFT (and BSE/GW, wavefunction methods) for organic chromophores; global hybrids with 20 to 30% exact exchange (e.g. PBE0) usually do best for lambda_max. A 2024 benchmark with CC3 references (arXiv 2407.09060): https://arxiv.org/html/2407.09060v2
- Key point from that paper: humans resolve hue changes of about 0.5 to 1 nm in the blue-green (about 0.005 eV), far below TD-DFT error bars, so TD-DFT alone does not give precise colour.
- Typical quoted TD-DFT error for vertical excitations: about 0.2 to 0.3 eV. **[U]** (commonly cited figure; not confirmed this session).
- Di Tommaso et al. 2017 (J. Comput. Chem.) map ab initio UV-vis spectra of rigid dyes in solution to CIELAB: https://onlinelibrary.wiley.com/doi/10.1002/jcc.24774 [S]

### 1.6 Databases of ab initio optical constants [S]

- Petousis et al., "High-throughput screening of inorganic compounds for the discovery of novel dielectric and optical materials", Scientific Data 4, 160134 (2017). DOI 10.1038/sdata.2016.134. DFPT (PBE) dielectric tensors for 1,056 compounds, integrated into the Materials Project; electronic dielectric constant used to estimate refractive index, about 6% deviation from experiment reported. https://pmc.ncbi.nlm.nih.gov/articles/PMC5315501
- Materials Project only gives the static electronic epsilon (one number), not epsilon(omega) across the visible. A renderer needs n(lambda), k(lambda); the static value only yields a dispersionless index.
- refractiveindex.info (Polyanskiy, Scientific Data 2024) is the de facto renderer-facing source, but it is **experimental**, not ab initio. https://refractiveindex.info

---

## 2. Gemstone and diamond rendering with dispersion

### 2.1 Guy and Soler (2004): "Graphics Gems Revisited: Fast and Physically-Based Rendering of Gemstones" [V]

- ACM Transactions on Graphics 23(3) (SIGGRAPH 2004). DOI 10.1145/1015706.1015708. HAL: https://inria.hal.science/inria-00510165
- Modeled: Fresnel reflection with **polarization** (coherency matrices), **dispersion** ("fire"), **birefringence** (o-ray / e-ray doubling), **pleochroism/dichroism**, colour shift from measured spectral absorbance, darkening due to polarization.
- Approximated: only 3 wavelengths (R, G, B) for GPU reasons, with absorbance values derived from measured spectra through colour matching functions rather than read at single wavelengths; wavelengths treated independently (no fluorescence); e/o polarizations treated as linear (really slightly elliptical); facet tree depth limited to 2 or 3 internal reflections; 12 to 30 fps at depth 2 to 3. Material inputs (n, absorbance) are **measured**, not ab initio.

### 2.2 GIA ray-tracing studies of the round brilliant [S]

- Hemphill, Reinitz, Johnson, Shigley, "Modeling the Appearance of the Round Brilliant Cut Diamond: An Analysis of Brilliance", Gems & Gemology 34(3), 1998. Metric: weighted light return (WLR). https://www.gia.edu/doc/Modeling-the-Appearance-of-the-Round-Brilliant-Cut-Diamond-An-Analysis-of-Brilliance.pdf
- Reinitz, Johnson, Hemphill, et al., "... An Analysis of Fire, and More About Brilliance", Gems & Gemology 37(3), 2001. Metric: dispersed colored light return (DCLR). [S for title, U for metric name]
- Moses et al., "A Foundation for Grading the Overall Cut Quality of Round Brilliant Cut Diamonds", Gems & Gemology Fall 2004: https://www.gia.edu/gems-gemology/fall-2004-grading-cut-quality-brilliant-diamond-moses
- Inputs: measured refractive index / dispersion of diamond, idealised geometry, idealised illumination. Physically based geometric optics; no wave effects.

### 2.3 Tolkowsky (1919): "Diamond Design" [S]

- Marcel Tolkowsky, "Diamond Design: A Study of the Reflection and Refraction of Light in a Diamond" (London, 1919). Proposed pavilion 40.75 deg, crown 34.5 deg, table 53%.
- Approximations: 2D analysis, knife-edge girdle, rays followed for at most two internal reflections, qualitative treatment of fire vs brilliance trade-off. Secondary source: https://www.pricescope.com/wiki/diamonds/tolkowsky-ideal-cut-diamond (secondary sources disagree on whether it was a thesis).

### 2.4 DiamCalc (OctoNus) and commercial light-performance tools [S]

- DiamCalc: ray-tracing diamond cut evaluation and photorealistic rendering, developed by OctoNus (with Moscow State University researchers). Manual: https://bern.octonus.com/oct/download/files/DiamondCalculator3_2beta.pdf ; overview: https://files.whiteflash.com/diamond-education/diamcalc
- Patent literature uses DiamCalc geometry exported to ZEMAX for dispersion studies with paired wavelengths (e.g. 519 and 521 nm), e.g. US7834987B2: https://patents.google.com/patent/US7834987B2/en
- "Sarin": Sarin / Sarine Technologies make proportion scanners and a commercial "light performance" grading service (brilliance, fire, sparkle). **[U]**: not checked this session.

### 2.5 Other gem / dispersion rendering (cited by Guy and Soler) [S]

- Yuan et al. 1988 (dispersive ray tracing of diamonds); Thomas 1986 (dispersive ray tracing); Sun, Fracchia, Drew, Calvert 1999/2000 (spectral rendering and dispersion); Wolff and Kurlander 1990 (polarization ray tracing); Tannenbaum et al. 1994 (birefringence, calcite). Weidlich and Wilkie 2008 "Realistic rendering of birefringency in uniaxial crystals" (TOG): https://www.cg.tuwien.ac.at/research/publications/2008/weidlich_2008_magwpt/ [S]

---

## 3. Biophysically based rendering of plants, skin, hair, turbid media

### 3.1 Plants

- **Baranoski and Rokne (1997) ABM**: "An Algorithmic Reflectance and Transmittance Model for Plant Tissue", Computer Graphics Forum (Eurographics 1997). Monte Carlo random walk through leaf tissue layers with pigment absorption curves (chlorophyll, carotenoids), cell refractive indices, cuticle and mesophyll structure. https://diglib.eg.org/handle/10.2312/8369 [S]
- **ABM-B / ABM-U** (bifacial / unifacial leaves): listed as online models by the Natural Phenomena Simulation Group, Waterloo (email interface, code not released): https://www.npsg.uwaterloo.ca/models.php [V that they exist]. Baranoski and Eng, IEEE TGRS 45(8):2593-2599 (2007) covers sieve and detour effects in the 750 to 2500 nm range [S]; whether that paper is the canonical ABM-B/ABM-U reference is **[U]**.
- **PROSPECT** (remote sensing, not graphics): Jacquemoud and Baret, Remote Sensing of Environment 34 (1990); plate model with pigment concentrations, water, dry matter as inputs. PROSPECT-D (Féret, Gitelson, Noble, Jacquemoud, RSE 193:204-215, 2017) adds anthocyanins; PROSPECT-PRO (2021) proteins. [S] Python implementation paper: https://joss.theoj.org/papers/10.21105/joss.06027.pdf
- Pigment absorption spectra used as inputs (e.g. chlorophyll a/b) are measured in vitro (PhotochemCAD database, Taniguchi and Lindsey) **[U]**, not computed ab initio.
- What remains approximated in leaf models: cell geometry is idealised (layers, plates, or random walks), pigment in vivo spectra are shifted vs in vitro, scattering is geometric optics.

### 3.2 Skin, blood, iris

- **BioSpec**: Krishnaswamy and Baranoski, "A Biophysically-Based Spectral Model of Light Interaction with Human Skin", Computer Graphics Forum 23(3) (Eurographics 2004), DOI 10.1111/j.1467-8659.2004.00764.x. Layered Monte Carlo with melanin, hemoglobin, beta-carotene, bilirubin; compared with measured skin data. https://diglib.eg.org/handle/10.2312/CGF.v23i3pp331-340 [S]
- NPSG also hosts HyLIoS (hyperspectral skin), CLBlood, ILIT (iris), SPLITS (sand), SPLITSnow. [V existence]
- Donner and Jensen 2006, "A Spectral BSSRDF for Shading Human Skin" (EGSR) parameterised by melanin and hemoglobin fractions. **[U]** (not re-checked).
- Jacques, "Optical properties of biological tissues: a review", Phys. Med. Biol. 58 R37 (2013): standard compilation of tissue absorption/scattering. **[U]** (not re-checked).

### 3.3 Hair and fibers from cross-section geometry (wave optics)

- Xia, Walter, Michielssen, Bindel, Marschner, "A Wave Optics Based Fiber Scattering Model", ACM TOG (SIGGRAPH Asia 2020), DOI 10.1145/3414685.3417841. 2.5D full-wave simulation from the fiber's 2D cross section. https://rgb.cs.cornell.edu/papers/a-wave-optics-based-fiber-scattering-model [S]
- Follow-up: Xia, Walter, Hery, Maury, Michielssen, et al., "A Practical Wave Optics Reflection Model for Hair and Fur" (SIGGRAPH 2023). [S]

### 3.4 Lorenz-Mie theory for turbid media (milk, clouds)

- Frisvad, Christensen, Jensen, "Computing the Scattering Properties of Participating Media Using Lorenz-Mie Theory", ACM TOG 26(3) (SIGGRAPH 2007), DOI 10.1145/1276377.1276452. Generalised Lorenz-Mie for absorbing host media; milk appearance from fat and protein content (particle size distributions). https://cseweb.ucsd.edu/~henrik/papers/lorenz_mie_theory/ [S]
- Approximated: particles treated as spheres with assumed size distributions; refractive indices of constituents from literature.
- Clouds: Mie phase functions for water droplets are standard in cloud rendering (e.g. Bouthors et al. 2008, "Interactive multiple anisotropic scattering in clouds"). **[U]**

---

## 4. Wave-optics and structural colour from microstructure

- **Stam 1999**, "Diffraction Shaders", SIGGRAPH 1999. Early wave-optics BRDF from surface height statistics. **[U]** (not re-checked)
- **Musbach, Meyer, Reitich, Oh (2013)**, "Full Wave Modelling of Light Propagation and Reflection", Computer Graphics Forum. FDTD on nanostructured surfaces, computer-generated Morpho butterfly. https://diglib.eg.org/items/06186d3e-3925-4b56-8b16-76ec80a924e2 [S]. Musbach PhD thesis (U. Minnesota, 2016): https://conservancy.umn.edu/items/d6474b5c-cc78-4be0-94b0-499d8bf9c5e8 [S]
- **Okada et al. (2013)**, "Rendering Morpho butterflies based on high accuracy nano-optical simulation", J. Optics (Japan). https://ouci.dntb.gov.ua/works/4O8KoJrl [S for existence; details U]
- **Dhillon, Teyssier, Single, Gaponenko, Milinkovitch, Zwicker (2014)**, "Interactive Diffraction from Biological Nanostructures", Computer Graphics Forum 33(8):177-188, DOI 10.1111/cgf.12425. Snake-skin nanostructures measured by AFM, turned into diffraction BRDFs. [S]
- **Belcour and Barla (2017)**, "A Practical Extension to Microfacet Theory for the Modeling of Varying Iridescence", ACM TOG 36(4):65 (SIGGRAPH 2017), DOI 10.1145/3072959.3073620. Thin-film (Airy) interference on a microfacet base, anti-aliased for RGB engines; used in Unity HDRP. https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html [S]
- **Yan, Hašan, Walter, Marschner, Ramamoorthi (2018)**, "Rendering Specular Microgeometry with Wave Optics", ACM TOG 37(4):75, DOI 10.1145/3197517.3201351. Gabor-kernel wave optics over high-res normal maps; colour glints. https://rgb.cs.cornell.edu/papers/rendering-specular-microgeometry-with-wave-optics/ [S]
- **Yu, Xia, Walter, Michielssen, Marschner (2023)**, "A Full-Wave Reference Simulator for Computing Surface Reflectance", ACM TOG 42(4), DOI 10.1145/3592414. GPU boundary-element method (AIM accelerated) on up to 60x60x10 wavelength domains; shows existing approximate wave models fail for some surfaces. https://blaire9989.github.io/assets/1_BEMsim3D/project.html [S]
- Common limitation: these start from a **given** microgeometry and **given** bulk refractive indices (measured), so structure is first-principles at the Maxwell level, not at the atomic level.

### 4.1 Microstructure-to-appearance via homogenisation (graphics)

- Zhao, Jakob, Marschner, Bala (2011), "Building Volumetric Appearance Models of Fabric using Micro CT Imaging" (SIGGRAPH 2011). **[U]**
- Meng et al. (2015), "Multi-scale modeling and rendering of granular materials" (SIGGRAPH 2015). **[U]**
- Moon, Walter, Marschner (2007), "Rendering discrete random media using precomputed scattering solutions" (EGSR 2007). **[U]**
- These are the graphics analogue of Bruggeman/effective-medium homogenisation used by Prandini for two-phase alloys.

---

## 5. Atomistic / molecular visualisation that tries to be physically based

- **VMD + TachyonL-OptiX** (John Stone et al.): GPU ray tracing with ambient occlusion, shadows, depth of field, progressive sample accumulation, OptiX denoising; interactive for "a few million atoms". https://www.ks.uiuc.edu/Research/vmd/current/optix.html [S]. Stone et al., "Atomic Detail Visualization of Photosynthetic Membranes with GPU-Accelerated Ray Tracing", Parallel Computing (2016): https://pmc.ncbi.nlm.nih.gov/articles/PMC5063251 [S]
- QuteMol (Tarini, Cignoni, Montani, IEEE TVCG 2006): ambient occlusion for molecules. **[U]**
- Blender-based path-traced molecular art (e.g. Molecular Nodes add-on) and Goodsell-style illustration. **[U]**
- **Important conceptual caveat** [U, physics reasoning]: atoms (about 0.1 to 0.3 nm) are far below visible wavelengths (400 to 700 nm), so "photorealistic atoms" is a depiction convention, not an optical simulation. Ambient occlusion and path tracing in molecular graphics apply macroscopic shading to spheres that have no real optical surface.
- **Counter-example, Euclideon "Unlimited Detail" (2010 to 2011)**: marketed point-cloud / voxel rendering as "3D atoms". The "atoms" are colored sample points with artist or scanned colours, no physics. Criticised publicly (Markus Persson called it a scam; John Carmack was skeptical). https://en.wikipedia.org/wiki/Euclideon ; https://gamedeveloper.com/programming/unlimited-detail-engine-creator-champions-voxels-dispels-criticism ; X-Plane dev blog: https://developer.x-plane.com/2011/08/point-clouds-are-the-technology-of-the-future-and-always-will-be/ [S]

---

## 6. End to end atoms -> optics -> image, and scale limits

### 6.1 What exists

- No project was found that simulates a macroscopic, heterogeneous object (a grass blade, a pencil) atom by atom through to a rendered image. This is a search result, not proof of absence.
- Closest real pipelines are **bulk-crystal -> dielectric function -> Fresnel/BRDF -> renderer**:
  - Prandini et al. 2019 (metals, Mitsuba). [V]
  - Tomczak et al. 2013 (pigments, adds a mesoscale layer model, outputs colour not a 3D render). [S]
- These work because a crystal is periodic: a few-atom unit cell represents 10^23 atoms. Disorder is handled with SQS supercells (tens to hundreds of atoms) and phase mixtures with effective-medium theory.

### 6.2 Scale estimates [calc]

- Grass blade (10 cm x 5 mm x 0.2 mm, density about 0.9 g/cm3, 80% water): about 0.09 g, about **9 x 10^21 atoms**.
- Pencil (see section 8): about **3 x 10^23 atoms**.
- Computable sizes (section 8.2): DFT routinely 10^2 to 10^3 atoms (record-class DFT about 6 x 10^5 electrons); ML-potential MD up to about 2 x 10^10 atoms for about 1 ns; classical pair-potential MD up to 2 x 10^13 atoms for short runs.
- Gap: 10^8 to 10^21 in atom count, plus 10^11 to 10^12 in time for processes lasting seconds to minutes.

### 6.3 Multiscale / homogenisation chain that is actually used [U for the generic framing]

1. Electronic structure (DFT, GW, BSE, TD-DFT) on a unit cell or molecule -> epsilon(omega) or absorption cross-section.
2. Effective medium / Mie / plate models on micro-structure (grains, cells, droplets, fibers) -> absorption and scattering coefficients, phase function, or BRDF/BSDF.
3. Radiative transfer (path tracing) on macroscopic geometry -> image.
Each step discards microscopic detail that does not affect far-field optics, which is why rendering never needs atom-by-atom simulation.

---

## 7. Thermal effects

- **Blackbody emission in renderers**: pbrt book (Planck function, normalized blackbody), https://pbr-book.org/3ed-2018/Light_Sources/Light_Emission [S]; Mitsuba 3 `blackbody` spectrum plugin (spectral mode only), https://mitsuba.readthedocs.io/en/latest/src/generated/plugins_spectra.html [S]; Blender Cycles Blackbody node (converts temperature to RGB) **[U]**.
- **Wilkie and Weidlich (2011)**, "A Physically Plausible Model for Light Emission from Glowing Solid Objects", Computer Graphics Forum (EGSR 2011). Applies Kirchhoff's law (emissivity = absorptivity at equilibrium), so coloured objects glow with hues that depart from the blackbody sequence. https://cgg.mff.cuni.cz/?p=1575 [S]
- **Temperature-dependent optics in physics** (not seen used in a renderer):
  - Diamond dn/dT about 1.0 x 10^-5 per K at 632.8 nm, 20 C (Patterson, as quoted); Ioffe gives dn/dT = 4.04 x 10^-6 n per K at 300 K (about 9.6 x 10^-6 per K for n = 2.38 [calc]); at 1.56 um it rises from 0.6 x 10^-5 (300 K) to 2.0 x 10^-5 per K (1300 K) (Yurov et al.). https://www.ioffe.ru/SVA/NSM/Semicond/Diamond/optic.html [V for Ioffe], others [S]
  - Diamond gap temperature coefficient: dEg/dT = -(5.4 +/- 0.5) x 10^-5 eV/K at 300 K; direct gap at Gamma: -6 x 10^-4 eV/K. https://www.ioffe.ru/SVA/NSM/Semicond/Diamond/bandstr.html [V]
  - Hot tungsten emission agrees with Kirchhoff's law using a Drude model for W (arXiv 1303.0245). [S]
  - Ab initio temperature dependence requires electron-phonon renormalisation (zero-point renormalisation for diamond is about 0.4 eV: Chen and Pasquarello list expt 5.48 eV vs 5.88 eV with ZPR removed). [V for the table values]
- Thermal-IR rendering survey: Eurographics MAM 2018 paper: https://diglib7.eg.org/bitstream/handle/10.2312/mam20181198/037-040.pdf [S]

---

## 8. Extended scope: an atom-accurate burning pencil

### 8.1 Reactive MD of combustion and pyrolysis

| Work | Method | System | Size | Simulated time | Status |
|---|---|---|---|---|---|
| Nomura, Kalia, Nakano, Vashishta, CPC 178:73-87 (2008) | parallel ReaxFF | RDX (energetic material) | **1.01 x 10^9 atoms** (scaling test, 131,072 BlueGene/L procs, efficiency 0.998) | benchmark | [S] https://sites.usc.edu/cacs/files/2020/12/Nomura-PReaxFF-CPC08.pdf |
| Nomura et al., XRMD, CPC (2015) | extended-Lagrangian reactive MD | scaling test | **6.76 x 10^10 atoms** (786,432 BG/Q cores, weak-scaling 0.977) | benchmark | [S] https://sites.usc.edu/cacs/files/2020/12/Nomura-XRMD-CPC15.pdf |
| Castro-Marcano et al. (Penn State) | ReaxFF | Illinois No. 6 coal pyrolysis | 51,001 atoms, 728 molecules | 250 ps at 2000 K | [S] https://pure.psu.edu/en/publications/reaxff-molecular-dynamics-pyrolysis-simulations-of-a-large-scale-/ |
| Zheng, Li et al., GMD-Reax / VARxMD | GPU ReaxFF | lignin; Liulin coal | about 15,920 (lignin); 28,351 (coal) | ps to ns | [S] (Energy & Fuels 28:522, 2014 for coal) |
| ReaxFF cellulose pyrolysis (2021 conf. paper, JSME Kanto) | ReaxFF (LAMMPS) | 6 cellulose chains, DP 200 | 25,212 atoms | ps scale | [S] https://www.jstage.jst.go.jp/article/jsmekanto/2021.27/0/2021.27_10C06/_article/-char/en |
| Cellulose microfibril decomposition, Cellulose (2021) | ReaxFF | amorphous / partly crystalline cellulose | not retrieved | not retrieved | [S] https://link.springer.com/10.1007/s10570-021-04084-2 |
| Xiao et al., Bioresource Technology (2024) | Deep Potential (ML) | cellulose pyrolysis above 1073 K | not retrieved | not retrieved | [S] https://www.pubmed.gov/38490462/ |
| Chenoweth, van Duin, Goddard, J. Phys. Chem. A 112 (2008) | ReaxFF | hydrocarbon oxidation | small (10^2 to 10^3 atoms) | ps to ns | [U] |
| van Duin NIST slides (2010) | ReaxFF (LAMMPS) | hydrocarbon combustion at 2500 K | 12,000 atoms, 4 procs, 4 h | not stated | [S] https://www.ctcms.nist.gov/potentials/Download/2010Workshop/NIST_vanDuin_July2010.pdf |
| Zeng, Cao, Xu, Zhu, Zhang, Nat. Commun. 11:5713 (2020) | neural-network potential | 100 CH4 + 200 O2 (900 atoms [calc]) | 900 atoms | 1 ns | [S] https://pmc.ncbi.nlm.nih.gov/articles/PMC7658983 |
| Poovathingal, Schwartzentruber, van Duin et al., J. Phys. Chem. A (2013) | ReaxFF | hyperthermal atomic-O oxidation of HOPG graphite | not retrieved | sequential impacts | [S] https://pure.psu.edu/en/publications/large-scale-computational-chemistry-modeling-of-the-oxidation-of-/ |
| Liang et al., PCCP (2024) | ReaxFF | graphene gasification in O2/H2O/CO2 | not retrieved | not retrieved | [S] https://pubs.rsc.org/en/content/articlelanding/2024/cp/d4cp01166j |

Notes:
- Reactive MD of biomass is run at elevated temperatures (often 1500 to 3000 K) to compress chemistry into picoseconds; papers acknowledge the temperature shift is an artefact of the ps time window. [S]
- Wood is cellulose + hemicellulose + lignin (roughly 5:2:3 by mass in hardwood models, per a 2025 Sci. Rep. ReaxFF paper) plus water and extractives. [S]
- No million-atom ReaxFF wood or cellulose combustion run was found. The billion-atom ReaxFF runs are scaling benchmarks on energetic materials, not long physical trajectories.

### 8.2 Largest MD simulations (records)

| Year | Work | Potential | Atoms | Time / throughput | Hardware | Status |
|---|---|---|---|---|---|---|
| 2013 | Eckhardt et al., "591 TFLOPS Multi-Trillion Particles Simulation on SuperMUC" (ISC 2013), ls1 mardyn | Lennard-Jones (single-site) | > 4 x 10^12 | benchmark | SuperMUC, 146,016 cores | [S] https://mb.uni-paderborn.de/fileadmin-mb/tdy/Publikationen/Veroeffentlichungen/isc13_mardyn_supermuc.pdf |
| 2019 | Tchipev et al., "TweTriS: Twenty Trillion-atom Simulation", IJHPCA | Lennard-Jones (ls1 mardyn, autopas-like) | 2 x 10^13 | benchmark, 1.33 PFLOPS | SuperMUC-NG [U for machine] | [S] https://portal.fis.tum.de/en/publications/twetris-twenty-trillion-atom-simulation/ (author list [U]) |
| 2020 | Jia, Wang, Lu, et al. (Zhang, Car, E, Lin), "Pushing the limit of molecular dynamics with ab initio accuracy to 100 million atoms with machine learning", SC20, **Gordon Bell Prize 2020** | Deep Potential (DeePMD-kit) | 1.27 x 10^8 (copper and water) [U for exact count] | > 1 ns of 10^8 atoms per day | Summit, full machine, 91 PFLOPS FP64 | [S] https://www.acm.org/media-center/2020/november/gordon-bell-prize-2020 |
| 2021 | Nguyen-Cong, Willman, Moore, Oleynik, et al., SC21, Gordon Bell finalist | SNAP (ML) | 1 x 10^9 carbon for 1 ns; separate 2 x 10^10-atom run | 1 ns in 24 h wall clock on 4,650 nodes | Summit (27,900 GPUs for the 20 B run) | [S] https://sc21.supercomputing.org/proceedings/tech_paper/tech_paper_pages/gb104.html |
| 2023 | Kozinsky group (Musaelian et al.), "Scaling the leading accuracy of deep equivariant models to biomolecular simulations of realistic size", SC23, Gordon Bell finalist | Allegro (equivariant ML) | 4.4 x 10^7 (solvated HIV capsid); scaling to 1.26 x 10^8 | about 100 timesteps/s | Perlmutter, up to 5,120 A100 | [S] https://arxiv.org/pdf/2304.10061 |
| 2023 | Das, Gavini et al., **Gordon Bell Prize 2023** | DFT (DFT-FE, ML exchange-correlation) | 619,124 electrons (not MD) | 659.7 PFLOPS | Frontier, 8,000 nodes | [S] https://www.acm.org/media-center/2023/november/gordon-bell-prize-2023 |
| 2024 | Barca et al., "Breaking the Million-Electron and 1 EFLOP/s Barriers: Biomolecular-Scale Ab Initio Molecular Dynamics Using MP2 Potentials", **Gordon Bell Prize 2024** | fragment MP2 AIMD | > 2 x 10^6 electrons | a few AIMD time steps | Frontier, 9,400 nodes | [S] https://www.acm.org/media-center/2024/november/gordon-bell-prize-2024 |
| 2025 | Gordon Bell Prize 2025 went to a tsunami digital twin (not MD). | | | | | [S] https://news.utexas.edu/2025/11/20/ut-austin-led-team-wins-gordon-bell-prize-for-breakthrough-research-on-real-time-tsunami-digital-twin/ |

Notes: the table is not exhaustive (no systematic sweep of 2022 to 2026 ML-MD records was done). Plain AIMD is typically about 100 atoms for about 10 ps (as stated by the 2020 Gordon Bell team). [S]

### 8.3 How many atoms in a pencil, and what fraction is simulable [calc]

Assumptions (stated, not measured): hexagonal pencil 7.5 mm across flats, 175 mm of wood, 2 mm core diameter; incense cedar about 0.39 g/cm3 **[U]**; core (graphite + kaolin-type clay, roughly 65:35) about 2.0 g/cm3 **[U]**; wood taken as 90% cellulose-like (C6H10O5) and 10% water by mass. Paint, ferrule and eraser ignored.

- Wood: 7.98 cm3, about 3.1 g, about 8.0 x 10^22 atoms/g -> **2.5 x 10^23 atoms**.
- Core: 0.55 cm3, about 1.1 g, about 4.7 x 10^22 atoms/g -> **5.1 x 10^22 atoms**.
- Total: about **3 x 10^23 atoms** (about half a mole of atoms). Estimated pencil mass about 4.2 g plus fittings, consistent with typical 4 to 7 g pencils **[U]**.

Fraction simulable at once:

| Capability | Atoms | Fraction of pencil |
|---|---|---|
| Lennard-Jones record (non-reactive, no chemistry) | 2 x 10^13 | 7 x 10^-11 |
| Reactive MD record (XRMD benchmark) | 6.8 x 10^10 | 2 x 10^-13 |
| ML potential, 1 ns trajectory (SNAP carbon) | 1 x 10^9 to 2 x 10^10 | 3 x 10^-15 to 7 x 10^-14 |
| ReaxFF billion-atom benchmark | 1 x 10^9 | 3 x 10^-15 |
| Typical published ReaxFF biomass pyrolysis | 1 x 10^4 to 5 x 10^4 | about 10^-19 |
| DFT-level | 10^2 to 10^3 | about 10^-21 |

Time gap: a pencil burning for about 10 minutes (600 s) vs about 1 ns of ML-MD is a factor of about **6 x 10^11**. Combined with the atom gap, a "perfect atom-accurate burning pencil" is roughly 10^24 or more beyond present capability (rough product, ignoring that cost is not simply linear).

### 8.4 Multiscale combustion chain and flame rendering from chemistry

Typical chain [U for the generic framing; individual items as marked]:
1. DFT / coupled cluster: reaction barriers and rate constants for key steps (e.g. levoglucosan formation, C-O cleavage).
2. ReaxFF or ML potentials: mechanism discovery at 10^3 to 10^5 atoms, ps to ns, elevated temperature (section 8.1).
3. Lumped kinetic mechanisms for biomass pyrolysis and gas-phase oxidation (e.g. Ranzi et al., "Chemical kinetics of biomass pyrolysis", Energy & Fuels 2008 **[U]**), plus soot models (HACA growth, PAH nucleation) **[U]**.
4. CFD: DNS with detailed chemistry for small flames (S3D: Chen et al., "Terascale direct numerical simulations of turbulent combustion using S3D", Computational Science and Discovery 2, 2009 [S] https://www.osti.gov/biblio/948316-terascale-direct-numerical-simulations-turbulent-combustion-using-s3d ; reduced 22-species ethylene/air mechanism used in later S3D runs [S]); LES / fire codes (e.g. NIST FDS) for wood fires **[U]**.
5. Radiation: soot emission and absorption (Rayleigh/Mie small-particle limit, roughly blackbody-like continuum), plus molecular band emission (CH*, C2*, H2O, CO2) -> spectral radiance -> renderer.

Graphics work that renders flames from physics or chemistry:
- **Nguyen, Fedkiw, Jensen (2002)**, "Physically Based Modeling and Animation of Fire", ACM TOG 21(3) (SIGGRAPH 2002). Level-set thin reaction zone, incompressible flow; hot gas and soot rendered with blackbody emission; blue core from radicals. https://graphics.stanford.edu/papers/fire-sg02/ [S]
- **Pegoraro and Parker (2006)**, "Physically-Based Realistic Fire Rendering", Eurographics Workshop on Natural Phenomena, DOI 10.2312/NPH/NPH06/051-059. Derives spectral absorption, emission and scattering of flame species from molecular physics instead of ad hoc models; adds refraction and visual-adaptation tone mapping; renders coloured flames. https://diglib.eg.org/items/60274f05-4f1f-451c-8e86-bc203abd016d [S]. Treatment of soot specifically: **[U]**.
- **Pirk, Jarząbek, Hädrich, Michels, Pałubicki (2017)**, "Interactive Wood Combustion for Botanical Tree Models", ACM TOG 36(6):197 (SIGGRAPH Asia 2017). Moisture, charring, pyrolysis-driven combustion on particle tree models; compared with real wood burning. [S] https://history.siggraph.org/?p=210668
- **Hädrich, Banuti, Pałubicki, Pirk, Michels (2021)**, "Fire in Paradise: Mesoscale Simulation of Wildfires", ACM TOG (SIGGRAPH 2021). [S]
- Physics-driven fire reconstruction from multi-view images (arXiv 1804.05261). [S]
- Gap: no renderer found that takes soot volume fraction and species fields from a detailed-chemistry DNS of a burning wooden object and path-traces it with spectral radiative properties. This is the missing link for an "accurate burning pencil" render. [search result, not proof of absence]

---

## 9. Diamond reference values

| Quantity | Value | Source | Status |
|---|---|---|---|
| n at 589.3 nm (Na D) | **2.417** | Peter (1923) Sellmeier evaluated at 0.5893 um gives 2.4173 [calc] | [V] |
| Dispersion B-G (686.7 nm to 430.8 nm) | **0.044** | Peter (1923) formula gives 0.0444 [calc]; 0.044 is the standard gemmological value | [V calc] |
| Dispersion F-C (486.1 to 656.3 nm) | 0.025 | Peter formula gives 0.0256 [calc] | [V calc] |
| Sellmeier | n^2 - 1 = 0.3306 L^2/(L^2 - 0.1750^2) + 4.3356 L^2/(L^2 - 0.1060^2), L in um, valid 0.226 to 0.760 um, room temperature | F. Peter, Z. Phys. 15, 358-368 (1923), DOI 10.1007/BF01330487, as stored in refractiveindex.info database file `data/main/C/nk/Peter.yml` (https://github.com/polyanskiy/refractiveindex.info-database) | [V] |
| Alternative modern fit | CVD single crystal, 300 to 1650 nm (Turri et al., Optical Materials Express, about 2017) | https://www.osti.gov/biblio/2281750 (record surfaced in search) | [S]; coefficients not retrieved |
| Tabulated n, k 0.035 to 10 um | Phillip and Taft, Phys. Rev. 136, A1445 (1964), Kramers-Kronig of reflectance | refractiveindex.info `?shelf=3d&book=crystals&page=diamond` | [V] |
| Indirect gap | **5.47 eV** (Ioffe: 5.46 to 5.6 eV at 300 K; Chen and Pasquarello table: 5.48 eV) | https://www.ioffe.ru/SVA/NSM/Semicond/Diamond/bandstr.html | [V] |
| Direct gap at Gamma | **about 7.3 eV** (Ioffe: 7.3 to 7.4 eV) | same | [V] |
| epsilon_infinity (expt) | **5.70** | Yu and Cardona, Fundamentals of Semiconductors (2001), as cited in Yan et al. 2011 Table I; Ioffe lists dielectric constant 5.7 (diamond is non-polar, so static and high-frequency electronic values coincide to within measurement) | [V] |
| Long-wavelength limit of Peter Sellmeier | 1 + 0.3306 + 4.3356 = 5.666, n = 2.380 [calc]; IR index 2.375 (Ioffe) | extrapolation outside fit range | [calc] |
| LDA RPA epsilon_infinity, no local fields | 5.98 (n = 2.445 [calc]) | Yan, Mortensen, Jacobsen, Thygesen, PRB 83, 245122 (2011), Table I, GPAW; arXiv https://arxiv.org/abs/1104.1273 | [V] |
| LDA RPA epsilon_infinity, with local fields | 5.58 (n = 2.362 [calc]) | same | [V] |
| PAW (VASP) RPA, NLF / LF | 5.98 / 5.55 | Gajdoš, Hummer, Kresse, Furthmüller, Bechstedt, PRB 73, 045112 (2006), as cited in Yan et al. 2011 Table I | [V via citing table] |
| Remark | LDA/PBE agreement for diamond is partly fortuitous: gap underestimated (PBE 4.22 eV) raises epsilon, local-field effects lower it by 10 to 15%. ALDA kernel raises it further (Yan et al.). | | [V] |
| Band gaps by method | PBE 4.22, G0W0 5.59, QSGW0 5.85, QSGW 6.40, QSGW + bootstrap vertex 5.90, Shishkin et al. vertex 5.79; expt 5.48, expt + ZPR 5.88 eV | Chen and Pasquarello, PRB 92, 041115(R) (2015), Table I. https://infoscience.epfl.ch/record/212168/files/PhysRevB.92.041115.pdf | [V] |
| GW epsilon_infinity | RPA screening on QSGW bands underestimates dielectric constants by about 20% in general; e-h vertex corrections reduce the error (MAE 0.16 with QSGW-hat). Diamond-specific numbers are in figures, not tables. | Tal, Chen, Pasquarello, PRB 103, L161104 (2021). https://infoscience.epfl.ch/record/285150/files/PhysRevB.103.L161104.pdf | [V general statement]; diamond value **[U]** |
| Shishkin, Marsman, Kresse PRL 99, 246403 (2007) epsilon_infinity table | contains scGW and scGW + vertex dielectric constants incl. C | full text blocked this session | **[U]** |
| Materials Project mp-66 (DFPT PBE) electronic epsilon | not retrieved (site returned 403) | https://next-gen.materialsproject.org/materials/mp-66 | **[U]** |
| dn/dT | about 1.0 x 10^-5 per K at 632.8 nm, 20 C (Patterson); Ioffe 4.04 x 10^-6 n per K | see section 7 | [S] / [V] |

Implication for a "first-principles diamond render": plain DFT-RPA happens to land within about 5% of the experimental epsilon_infinity (n within about 2%), but the dispersion (fire) depends on the slope of n(lambda), which is set by the direct-gap region near 7.3 eV; PBE puts that region too low, so a scissor or GW correction plus local-field and excitonic effects (BSE) would be needed to get B-G dispersion right. **[U: reasoning, not a published result found this session]**

---

## 10. Concise summary: the most relevant examples

1. **Prandini, Rignanese, Marzari 2019**, npj Comput. Mater. 5:129. DFT-PBE -> IPA dielectric function -> reflectivity and colour -> Mitsuba renders of metals and alloys; empirical 0.1 eV broadening, no excitons, PBE d-band errors. https://www.nature.com/articles/s41524-019-0266-0
2. **Tomczak et al. 2013**, PNAS 110:904. Many-body ab initio absorption of CeSF and HgS pigments plus a mesoscale paint-layer model -> perceived colour. https://arxiv.org/abs/1301.0630
3. **Petousis et al. 2017**, Sci. Data 4:160134. DFPT dielectric and refractive index data for 1,056 compounds in the Materials Project (static only, about 6% error). https://pmc.ncbi.nlm.nih.gov/articles/PMC5315501
4. **Guy and Soler 2004**, ACM TOG 23(3). Real-time gemstones with dispersion, birefringence, pleochroism, polarization; 3 wavelengths, measured inputs. https://inria.hal.science/inria-00510165
5. **GIA round-brilliant modelling (Hemphill et al. 1998; Reinitz et al. 2001; Moses et al. 2004)**, brilliance and fire metrics from ray tracing. https://www.gia.edu/doc/Modeling-the-Appearance-of-the-Round-Brilliant-Cut-Diamond-An-Analysis-of-Brilliance.pdf
6. **Baranoski and Rokne 1997 ABM, and Krishnaswamy and Baranoski 2004 BioSpec**: biophysically based leaf and skin light transport from pigments and tissue structure. https://diglib.eg.org/handle/10.2312/8369 ; https://diglib.eg.org/handle/10.2312/CGF.v23i3pp331-340
7. **Frisvad, Christensen, Jensen 2007**: Lorenz-Mie from particle composition to milk appearance. https://cseweb.ucsd.edu/~henrik/papers/lorenz_mie_theory/
8. **Musbach et al. 2013 (FDTD Morpho) and Yu, Xia, Walter, Michielssen, Marschner 2023 (full-wave BEM reference)**: Maxwell-level reflectance from nanostructure. https://diglib.eg.org/items/06186d3e-3925-4b56-8b16-76ec80a924e2 ; https://blaire9989.github.io/assets/1_BEMsim3D/project.html
9. **Belcour and Barla 2017; Yan et al. 2018**: production-usable thin-film iridescence and wave-optics glints. https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html ; https://rgb.cs.cornell.edu/papers/rendering-specular-microgeometry-with-wave-optics/
10. **Pegoraro and Parker 2006; Nguyen, Fedkiw, Jensen 2002**: flame rendering with spectral species and soot/blackbody emission. https://diglib.eg.org/items/60274f05-4f1f-451c-8e86-bc203abd016d ; https://graphics.stanford.edu/papers/fire-sg02/
11. **Wilkie and Weidlich 2011**: Kirchhoff-law thermal glow of solids in a physically based renderer. https://cgg.mff.cuni.cz/?p=1575
12. **Scale anchors for atom-level ambitions**: DeePMD Gordon Bell 2020 (10^8 atoms, ns/day, ab initio accuracy), SNAP 2021 (10^9 atoms for 1 ns; 2 x 10^10 atoms), ReaxFF 1.01 x 10^9 atom benchmark (Nomura 2008), versus about 3 x 10^23 atoms in a pencil and about 10^22 in a grass blade. https://www.acm.org/media-center/2020/november/gordon-bell-prize-2020 ; https://sc21.supercomputing.org/proceedings/tech_paper/tech_paper_pages/gb104.html ; https://sites.usc.edu/cacs/files/2020/12/Nomura-PReaxFF-CPC08.pdf
