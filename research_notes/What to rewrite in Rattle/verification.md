# Verification precedents and SQLite-grade testing: what has been verified, at what cost, and what it bought (state as of December 2026)

Source notes. Items marked "(fetched)" were read in full or in large part this session. Items marked "(background, not re-fetched)" cite a canonical primary source I am confident exists but did not re-read this session; the report writer should treat their exact numbers as needing a spot check. Em dashes avoided per repo style.

## Q1. Verification precedents: what was verified, proof effort, performance, later bugs, deployment, what remains unverified

### Takeaway
Proof cost has collapsed from seL4's ~20:1 proof-to-code ratio and ~20 person-years (2009) to ~2-3:1 and ~1.5 verification person-years for Rust/Verus kernels (Atmosphere, SOSP 2025), and verified code now ships at hyperscale (Fiat Crypto in BoringSSL, HACL* in Firefox and Linux, EverParse on every Hyper-V packet, AWS's Dafny authorization engine at >1 billion calls/s, verified ML-KEM in AWS-LC and Windows SymCrypt). The deployed successes cluster in small, stable-spec, hot, security-critical leaf components (crypto primitives, parsers, policy evaluators); whole-system verification (kernels, file systems, distributed systems) remains mostly research-grade, and every project's residual bugs live in the unverified glue (front ends, shims, printers, specs).

### Cited Findings

**Kernels / hypervisors**
- seL4: first functionally verified general-purpose microkernel; proof is ~200,000 lines of Isabelle/HOL for ~8,700 lines of C; the kernel proof took ~11 person-years plus ~9 person-years for reusable tools/frameworks; proof-to-code ratio given as 20:1. (Figures as quoted in the Atmosphere SOSP 2025 paper, fetched: [Atmosphere paper](https://mars-research.github.io/doc/2025-sosp-atmo.pdf); original: [Klein et al., SOSP 2009](https://www.sigops.org/s/conferences/sosp/2009/papers/klein-sosp09.pdf) (background, not re-fetched).)
- seL4 performance is the benchmark other verified kernels compare to: seL4 IPC call/reply 1,026 cycles vs Atmosphere 1,058; map-a-page 2,650 cycles (seL4) vs 1,984 (Atmosphere) on CloudLab c220g5. ([Atmosphere SOSP 2025](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Proof-to-code ratios of prior verified systems, as tabulated by Atmosphere: seL4 (C+asm, Isabelle) 20:1; CertiKOS (C+asm, Coq) 14.9:1; SeKVM (C+asm, Coq) 6.9:1; Ironclad (Dafny) 4.8:1; NrOS (Rust/Verus) 10:1; VeriSMo (Rust/Verus) 2:1; Atmosphere (Rust/Verus) 3.3:1. ([Atmosphere SOSP 2025, Table 1](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Atmosphere (SOSP 2025, Utah/UC Irvine, Burtsev group): Rust microkernel verified in Verus for functional correctness (refinement of a high-level spec) plus a noninterference/isolation proof for a container configuration. 6K lines of executable code, 20.1K lines of proof (14.3K spec, 5.8K hints/proofs); < 2.5 person-years total, of which ~1.5 on verification; full verification in ~3.5 min single-thread on a server, <20 s on 32 threads on a laptop (i9-13900HX). Big-lock design to simplify verification. ([Atmosphere](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Atmosphere trusted computing base, explicitly listed: Verus front end (Rust+Verus to SMT), Z3, rustc code generation and toolchain, ~172 lines of assembly (entry/exit, interrupt handlers), ~3,000 lines of trusted Rust (core primitives, mutation of tracked ghost permissions), a minimal trusted boot loader, and hardware (CPU, microcode, DRAM, IOMMU). ([Atmosphere §5](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Atmosphere performance: user-level ixgbe driver hits 10GbE line rate (14.2 Mpps) with batch 32; Linux achieves 0.89 Mpps in the same benchmark due to per-packet syscalls; cross-process driver 2.3 Mpps/core unbatched, 11.1 Mpps batched; authors conclude "careful use of Rust allows Atmosphere to achieve performance comparable to carefully-optimized C." ([Atmosphere §6](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Verified page tables in Verus: Atmosphere's page table 4.3:1 proof ratio, 33 s verify; NrOS page table 13.3:1, 1m52s; verified mimalloc port 4.3:1; VeriSMo 2.0:1 but 61 min single-thread verification (VeriSMo relaxed SMT timeouts to cut proof lines). ([Atmosphere Table 2](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- An earlier (2023 KISV workshop) version of Atmosphere reported 7.5:1, so the published ratio fell as the design matured. ([KISV 2023 paper](https://mars-research.github.io/doc/2023-kisv-atmo.pdf), via search snippet)
- CertiKOS (Yale, OSDI 2016): concurrent OS kernel verified in Coq with certified concurrent layers. ([Gu et al., OSDI 2016](https://www.usenix.org/conference/osdi16/technical-sessions/presentation/gu)) (background, not re-fetched)
- Hyperkernel (SOSP 2017): "push-button" verification of an xv6-like kernel via Z3 with a finite (non-looping) syscall interface; Atmosphere notes push-button approaches require "numerous simplifying assumptions about the internal organization of the kernel and its interface." ([Nelson et al., SOSP 2017](https://unsat.cs.washington.edu/papers/nelson-hyperkernel.pdf) background; critique from [Atmosphere intro](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)

**Verus-based systems beyond kernels**
- Anvil (OSDI 2024, Jay Lepreau Best Paper): framework on Verus + kube-rs for writing Kubernetes controllers in Rust and proving "eventually stable reconciliation," a liveness property; three verified controllers (ZooKeeper, RabbitMQ, FluentBit). ([USENIX OSDI'24 page](https://www.usenix.org/conference/osdi24/presentation/sun-xudong); [GitHub anvil-verifier](https://github.com/anvil-verifier/anvil); [best paper per UWaterloo seminar page](https://cs.uwaterloo.ca/events/seminar-systems-networking-improving-reliability-of-modern-cloud-systems-with-verification-in-the-loop)) Note: Anvil shows liveness proofs are tractable in Verus at the application level, relevant because Rattle lists liveness as open.
- VeriSMo (OSDI 2024): verified security module for confidential VMs (AMD SEV-SNP) in Verus; 2.0:1 proof ratio. ([Atmosphere Table 1/2](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched; best-paper status not confirmed this session)

**Compilers**
- CompCert: Csmith (PLDI 2011) spent ~6 CPU-years fuzzing; CompCert was "the only compiler we have tested for which Csmith cannot find wrong-code errors," but they did find wrong-code bugs in its then-unverified front end. ([Yang, Chen, Eide, Regehr, PLDI 2011 preprint](https://www-old.cs.utah.edu/~regehr/papers/pldi11-preprint.pdf), via search)
- A 2022 study of CompCert's TCB says the two Csmith bugs were front-end elaboration corner cases; no bugs traced to axioms or OCaml extraction; "most bugs were found in the very last part of the back-end, which expands and prints assembly instructions" (i.e. the unverified asm printer). ([Monniaux & Boldo, "The Trusted Computing Base of the CompCert Verified Compiler"](https://arxiv.org/pdf/2201.10280), via search)
- CompCert's generated code is commonly characterized as roughly GCC -O1 quality; it is sold by AbsInt and used in safety-critical (avionics, nuclear) toolchains. ([CompCert site](https://compcert.org/)) (background, not re-fetched)
- CakeML: verified ML compiler that bootstraps itself and is verified end to end down to machine code for several ISAs (x86-64, ARMv8, RISC-V among them). ([cakeml.org](https://cakeml.org/)) (background, not re-fetched; no later-bug data found)

**Project Everest / Microsoft**
- EverCrypt (HACL* in F*/Low* compiled to C, plus Vale-verified assembly) claims performance that "matches or exceeds the best unverified implementations"; clients include Firefox and the Linux kernel. ([EverCrypt paper, S&P 2020](https://www.microsoft.com/en-us/research/uploads/prod/2019/10/evercrypt.pdf); [MSR blog](https://www.microsoft.com/en-us/research/blog/evercrypt-cryptographic-provider-offers-developers-greater-security-assurances/))
- Mozilla: Firefox was (they believe) the first major browser to ship formally verified crypto primitives; Firefox 77 adopted new HACL* 64-bit Curve25519 for a ~27% speedup over the previous code. ([Mozilla security blog, July 2020](https://blog.mozilla.org/security/2020/07/06/performance-improvements-via-formally-verified-cryptography-in-firefox/))
- EverParse (F*/Low*-generated verified binary-format validators): per Microsoft's IETF 123 (2025) slides, every network packet passing through Hyper-V's vSwitch is validated by EverParse-generated code (NVSP, RNDIS, OIDs, NDIS), with TCP and other formats in progress. ([IETF 123 UFMRG slides](https://datatracker.ietf.org/meeting/123/materials/slides-123-ufmrg-eerprse-00); [EverParse3D paper](https://microsoft.com/en-us/research/uploads/prod/2020/02/EverParse3D.pdf))
- Verified QUIC record layer and miTLS (TLS 1.3) exist as Everest research artifacts; miTLS never became a mainstream deployed TLS stack. ([Project Everest](https://www.microsoft.com/en-us/research/project/project-everest-verified-secure-implementations-https-ecosystem/)) (deployment assessment is my inference; no source found asserting miTLS production deployment)
- SymCrypt (Windows' crypto library) is being rewritten in Rust; Microsoft released proofs for Rust ML-KEM and SHA-3 via Aeneas (Rust MIR to pure Lean) with Lean specs written to track the NIST standard line by line; the verified Rust code is in Windows Insider builds; Eurydice compiles verified Rust to C. ([MSR blog: Verifying Rust cryptography in SymCrypt](https://microsoft.com/en-us/research/blog/verifying-rust-cryptography-in-symcrypt-from-standards-to-code); [arXiv 2609.15648, Scaling Verification of Cryptographic Software with Aeneas, Rust, and Lean](https://arxiv.org/pdf/2609.15648); [Rewriting SymCrypt in Rust](https://www.microsoft.com/research/blog/rewriting-symcrypt-in-rust-to-modernize-microsofts-cryptographic-library/))
- Cryspen separately ships a hax-verified Rust ML-KEM (libcrux). ([Cryspen](https://cryspen.com/tags/pqc/))

**Fiat Cryptography / Google**
- Fiat Crypto (MIT, S&P 2019) synthesizes correct-by-construction field arithmetic in Coq; its code replaced specialized code in BoringSSL, and the paper notes most use is via BoringSSL/Chrome (then ~60% browser share, ~90% of connections using X25519 or P-256 at the time; dated figure). ([Erbsen et al., Fiat Crypto paper](https://dspace.mit.edu/bitstream/handle/1721.1/131080/fiat-crypto.pdf))
- Google Android: memory-safety bugs fell below 20% of Android's vulnerabilities in 2025 for the first time; Google reports ~1000x lower memory-safety vulnerability density in Rust than in Android's C/C++, ~4x lower rollback rate for medium/large Rust changes and ~25% less review time. (Google's own data, not independently verified.) ([Google blog, 13 Nov 2025, "Rust in Android: move fast and fix things"](https://blog.google/security/rust-in-android-move-fast-fix-things/))

**AWS**
- AuthV2: AWS rewrote its core authorization engine (evaluated >1 billion times/second) in Dafny, compiled to Java, proved it behaviorally equivalent to the old Java engine (AuthV1) over a four-year effort, shadow/differential tested against 10^15 production samples, deployed in 2024 "without incident"; the ICSE talk page claims a threefold performance improvement while a re:Inforce 2024 session cited 65% (metrics unclear). ([ICSE 2025 paper "Formally Verified Cloud-Scale Authorization"](https://cdn.amazon.science/bb/40/22ac44f84f6d8eb625ac9666a00f/formally-verified-cloud-scale-authorization.pdf); [ICSE 2025 listing](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/119/Formally-Verified-Cloud-Scale-Authorization))
- AWS-LC ML-KEM/ML-DSA: imported unmodified from mlkem-native/mldsa-native (PQ Code Package, Linux Foundation PQCA); CBMC proves memory and type safety of the C; HOL Light via s2n-bignum proves functional correctness of hand-written (SLOTHY-optimized) AArch64/x86 assembly; a May 2026 AWS deck lists 36 ML-KEM and 27 ML-DSA proofs covering functional correctness, memory safety and constant-time; optimized assembly is 2.08-2.78x faster on Graviton and 1.5-2.0x on x86 than the C baseline; AWS-LC FIPS 3.0 was the first FIPS 140-3 validated library to include ML-KEM. ([HCSS 2026 slides, D. Kostic](https://www.sos-vo.org/system/files/2026-05/hcss2026-dkostic%20%281%29.pdf); [AWS Security Blog, AWS-LC FIPS 3.0](https://aws.amazon.com/blogs/security/aws-lc-fips-3-0-first-cryptographic-library-to-include-ml-kem-in-fips-140-3-validation); [NIST talk, Formal verification of cryptographic software at AWS](https://www.nist.gov/document/formal-verification-cryptographic-software-aws-current-practices-and-future-trends)) Note: this is a split-tool, non-end-to-end assurance story (C and asm proved by different tools, glue between them trusted).
- Cedar (AWS authorization language): implementation in Rust, formal model and proofs in Lean, differential random testing of Rust against the Lean model; Zelkova: SMT-based reasoning over IAM/S3 policies in production; Kani: CBMC-based bounded model checker for Rust, used on Firecracker and in the community "verify the Rust standard library" challenge. ([Cedar OOPSLA 2024](https://dl.acm.org/doi/10.1145/3649835); [Zelkova FMCAD 2018](https://www.amazon.science/publications/semantic-based-automated-reasoning-for-aws-access-policies-using-smt); [Kani](https://github.com/model-checking/kani)) (background, not re-fetched)

**Distributed systems and storage**
- IronFleet (SOSP 2015): Dafny-verified Paxos-based RSM (IronRSL) and sharded KV store (IronKV) with safety and liveness; Ironclad-family proof ratio ~4.8:1. ([Hawblitzel et al., SOSP 2015](https://www.microsoft.com/en-us/research/publication/ironfleet-proving-practical-distributed-systems-correct/), background; ratio from [Atmosphere Table 1](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Verdi (PLDI 2015): Coq framework; verified Raft linearizability. ([Wilcox et al., PLDI 2015](https://verdi.uwplse.org/)) (background, not re-fetched)
- Fonseca et al. (EuroSys 2017) studied IronFleet, Verdi and Chapar and found 16 bugs, all in unverified shims, specifications, or the verification tooling, none in verified core logic. ([An Empirical Study on the Correctness of Formally Verified Distributed Systems](https://dl.acm.org/doi/10.1145/3064176.3064183)) (background, not re-fetched)
- FSCQ (SOSP 2015): Coq crash-safe file system using Crash Hoare Logic; GoJournal (OSDI 2021) and DaisyNFS (OSDI 2022) built with Perennial/Goose (Iris in Coq) on Go code, with DaisyNFS performance comparable to Linux NFS for some workloads. ([FSCQ](https://pdos.csail.mit.edu/papers/fscq:sosp15.pdf); [DaisyNFS OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/chajed)) (background, not re-fetched)

**Hardware approaches**
- CHERI (Cambridge/SRI): capability hardware for spatial/temporal memory safety of unmodified-ish C; Arm Morello prototype; Microsoft CHERIoT for embedded; ISA specified formally in Sail. ([CHERI project](https://www.cl.cam.ac.uk/research/security/ctsrd/cheri/)) (background, not re-fetched). CHERI gives memory safety, not functional correctness, and requires new hardware, so it does not compete with Rattle on x86-64.

### Inferences
- Proof-to-code ratio has dropped by ~5-10x between seL4 (20:1) and Verus-era systems (2-4:1), because of SMT automation plus linear/ownership types that make most memory reasoning free. Rattle's linear-by-default types are the same lever; its dependent-type (AnTT) route will likely sit between Coq-style (high) and Verus-style (low) ratios unless it has comparable automation.
- Every verified project that later had bugs had them in the trusted seams: CompCert front end and asm printer, distributed-system shims, Atmosphere's 172 lines of asm and 3K lines of trusted Rust, AWS-LC's C/asm split. Rattle's "verified to bytes, verified backend, verified inline asm" removes two of the historically buggiest seams (asm printing and hand-asm glue), but its trusted source-to-MIR front end is exactly the CompCert-2011 bug location.
- Deployment success correlates with: a stable external spec (RFC, FIPS, NIST), a narrow API, being hot enough that performance wins justify the rewrite, and being attacker-facing. Crypto and parsers fit; kernels and file systems mostly have not escaped research.

### Gaps
- Exact person-year numbers for CompCert, CakeML, HACL*, IronFleet, DaisyNFS, AuthV2 were not re-verified this session.
- seL4's current per-architecture proof coverage (Arm/RISC-V/x86-64, binary verification, mixed-criticality) and deployment list not re-fetched; check sel4.systems.
- No source found on bugs found later in CakeML, HACL*, or EverParse-generated code.
- Google-specific formal verification beyond Fiat Crypto (e.g., any 2025-2026 verified Rust in Android/Chrome) not found.

## Q2. SQLite-grade testing, deterministic simulation, Antithesis, Jepsen: what is the testing bar a verified rewrite must beat?

### Takeaway
SQLite is the reference for exhaustive testing: ~590x more test code than library code, 100% branch and MC/DC coverage, four independent harnesses, and continuous structure-aware fuzzing; deterministic simulation (FoundationDB, TigerBeetle VOPR, Antithesis) is the analogous bar for distributed systems. Even the best simulation suites miss bugs in paths their generators don't reach (Jepsen on TigerBeetle, 2025), which is the strongest argument for proofs over tests.

### Cited Findings
- SQLite core: ~155.8 KSLOC of C (v3.42.0, 2023); test code ~92,053 KSLOC, i.e. 590x the library. Four harnesses: TCL (51,445 test cases), TH3 (proprietary, 1,055 KSLOC, 50,362 cases, ~2.4M instances per full-coverage run, ~248.5M in pre-release soak), SQL Logic Test (7.2M queries cross-checked vs PostgreSQL, MySQL, SQL Server, Oracle), dbsqlfuzz (proprietary structure-aware libFuzzer mutating SQL and DB file together). ([sqlite.org/testing.html](https://www.sqlite.org/testing.html), fetched; page updated 2026-04-21 but code-size figures date to 2023)
- SQLite claims 100% branch coverage and 100% MC/DC (the DO-178B Level A avionics standard) of the core via TH3, aided by 1,184 `testcase()` macros and 6,754 `assert()`s; anomaly testing covers OOM, I/O errors, crash/power loss (VFS that reorders and corrupts unsynced writes), and compound faults. ([sqlite.org/testing.html](https://www.sqlite.org/testing.html), fetched)
- Fuzzing history: AFL 2015-2019; OSS-Fuzz since 2016; dbsqlfuzz since late 2018 (~1 billion mutations/day), after which OSS-Fuzz reports "all but stopped"; Manuel Rigger's logic-bug fuzzers found many wrong-result bugs (type conversion/affinity); static analysis found "only a few bugs" and silencing warnings introduced more bugs than it found. ([sqlite.org/testing.html](https://www.sqlite.org/testing.html), fetched)
- TigerBeetle VOPR: deterministic, seed-plus-commit reproducible whole-cluster simulator injecting packet loss/reordering, partitions, and disk read/write corruption; 2025 change to byte-level corruption found two more bugs (including undetected padding corruption); added deterministic performance testing. ([VOPR docs](https://docs.tigerbeetle.com/about/vopr); [Feb 2025 newsletter](https://tigerbeetle.com/newsletters/2025-03-05-february-in-tigerland); [Aug 2025 newsletter](https://tigerbeetle.com/newsletters/2025-09-12-august-in-tigerland))
- TigerBeetle's 2026 "protocol-aware DST" post contrasts Jepsen-style and Antithesis-style outside-in testing (via user APIs, or a deterministic hypervisor) with VOPR's replica-level invariant checking, and notes TigerBeetle, like FoundationDB, has logical determinism in all database code. ([TigerBeetle blog, 20 Aug 2026](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst))
- Jepsen on TigerBeetle 0.16.11 (June 2025): no Strong Serializability violations as of 0.16.30 and "exceptional resilience to disk corruption," but found 2 safety/correctness issues (missing query results with multiple filters, #2544; wrong Java client debug timestamps), data loss on an undocumented reformat path, 7 crashes (panics on single-bit padding flips, upgrade assertion failures), and availability problems (requests never time out; one node failure could push latency to ~100 s). The query bug evaded all four index-scan fuzzers because none exercised the merge-join path; VOPR corrupted whole sectors so missed single-bit flips; cross-version upgrades were under-tested. ([Jepsen: TigerBeetle 0.16.11](https://jepsen.io/analyses/tigerbeetle-0.16.11), fetched)
- FoundationDB pioneered deterministic simulation testing of the full database in one process; Antithesis (founded by ex-FoundationDB engineers) sells a deterministic hypervisor to apply it to arbitrary software. ([TigerBeetle protocol-aware DST post](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst) for the comparison; [Antithesis](https://antithesis.com/)) (Antithesis lineage is background, not re-fetched)

### Inferences
- A verified rewrite of an SQLite-class component must match SQLite's behavior on its full test corpus (SLT gives a free differential oracle). The AWS AuthV2 model (prove equivalence + 10^15 shadow samples) shows proofs and differential testing are complementary, not substitutes.
- The Jepsen findings are the canonical evidence that testing is bounded by generator coverage; a functional-correctness proof of the query path would have eliminated #2544, but would not eliminate availability bugs (no timeouts) unless liveness is specified and proved, which Rattle lists as open.
- Fault-model bugs (single-bit corruption handling) are spec bugs: a proof only helps if the spec says "detect any single-bit corruption in padding."

### Gaps
- No FoundationDB primary paper fetched (SIGMOD 2021 "FoundationDB: A Distributed Unbundled Transactional Key Value Store" describes simulation).
- No quantitative Antithesis results found.

## Q3. Which parsers/protocols are most CVE-prone, and which bug classes do functional-correctness proofs eliminate versus not?

### Takeaway
Attacker-facing decoders written in C (image codecs, font renderers, TLS/X.509/ASN.1, HTTP framing, compression) dominate exploited-in-the-wild memory-corruption CVEs; libwebp CVE-2023-4863 is the archetype: a Huffman-table overflow in a hot, spec-defined decoder shipped in every browser and OS. Proofs of memory safety plus functional correctness eliminate this class outright, but not protocol-level DoS (HTTP/2 Rapid Reset), algorithmic DoS (regex backtracking), spec/logic flaws, side channels (unless separately proved), or supply-chain attacks (xz).

### Cited Findings
- CVE-2023-4863: heap buffer overflow in libwebp's lossless (VP8L) decoder, `BuildHuffmanTable`; libwebp validated Huffman tree consistency only after writing the invalid lookup tables; CVSS 8.8, CWE-787; exploited in the wild (reported by Apple SEAR and Citizen Lab); affects libwebp < 1.3.2, shipped in Chrome, Firefox, Android, Electron apps, etc. ([Cloudflare analysis](https://blog.cloudflare.com/uncovering-the-hidden-webp-vulnerability-cve-2023-4863); [Red Hat](https://access.redhat.com/security/cve/CVE-2023-4863); [Mozilla bug 1852649](https://bugzilla.mozilla.org/show_bug.cgi?id=1852649))
- Google reports memory-safety bugs fell below 20% of Android vulnerabilities only in 2025, against an industry baseline of ~70% memory-safety share. ([Google, Nov 2025](https://blog.google/security/rust-in-android-move-fast-fix-things/))
- Other archetypes (background, not re-fetched): FORCEDENTRY (CVE-2021-30860, JBIG2 decoder in Apple CoreGraphics, NSO zero-click) ([NVD](https://nvd.nist.gov/vuln/detail/CVE-2021-30860)); Heartbleed (CVE-2014-0160, OpenSSL TLS heartbeat bounds check) ([NVD](https://nvd.nist.gov/vuln/detail/CVE-2014-0160)); HTTP/2 Rapid Reset (CVE-2023-44487, protocol-level DoS, not a memory bug) ([NVD](https://nvd.nist.gov/vuln/detail/CVE-2023-44487)); xz/liblzma backdoor (CVE-2024-3094, supply-chain insertion into a compression library's build) ([NVD](https://nvd.nist.gov/vuln/detail/CVE-2024-3094)).
- EverParse exists precisely because binary-format parsers are the attack surface; Microsoft deployed it at the Hyper-V vSwitch guest/host boundary. ([IETF 123 slides](https://datatracker.ietf.org/meeting/123/materials/slides-123-ufmrg-eerprse-00))
- Verified-systems bugs that survived proof were in specs, shims, and unverified tool components (CompCert front end and asm printer; IronFleet/Verdi shims). ([CompCert TCB study](https://arxiv.org/pdf/2201.10280); [Fonseca et al. EuroSys 2017](https://dl.acm.org/doi/10.1145/3064176.3064183), background)
- Jepsen's TigerBeetle findings split cleanly: correctness bugs (missing results) are proof-eliminable; availability (no timeout) and fault-model gaps are not without liveness/fault specs. ([Jepsen](https://jepsen.io/analyses/tigerbeetle-0.16.11), fetched)

### Inferences
Bug-class matrix for a Rattle-style "memory safety + functional correctness to bytes" proof:
- Eliminated: OOB reads/writes, UAF, integer overflow leading to memory corruption, uninitialized reads, wrong output for valid input (relative to spec), miscompilation by the backend, inline-asm errors, deadlocks (via leveled mutexes).
- Eliminated only if the spec covers it: rejection of malformed input (parser must be specified as total and validating, EverParse-style), resource bounds (memory blow-up, decompression bombs), fault handling.
- Not eliminated: spec bugs (wrong RFC reading), protocol-level/algorithmic DoS unless complexity bounds are proved, timing/cache side channels (Rattle lists constant-time as open, whereas HACL*/Vale and AWS-LC's mlkem-native prove secret-independence), supply-chain/build attacks (partly mitigated if the binary bytes are what is verified), bugs in the trusted front end, hardware faults.
- Highest-value targets therefore: image/font/media decoders (libwebp, libpng, JBIG2, FreeType/HarfBuzz font parsing), X.509/ASN.1 DER parsing, HTTP/1.1 and HTTP/2 framing/HPACK, compression (zlib/zstd/brotli/xz decoders), regex engines (with linear-time guarantees proved). These are pure-function, spec-defined, hot, attacker-facing.

### Gaps
- No fetched quantitative CVE-by-component census (e.g., OSS-Fuzz or Project Zero in-the-wild 0-day spreadsheet breakdown by parser type). Project Zero's "0day In the Wild" tracker would supply this.
- Chromium "70% of high-severity bugs are memory safety" statistic not re-fetched (Chromium security page).

## Q4. Where did verification produce performance wins rather than losses?

### Takeaway
Verified code is now routinely at parity or faster than the unverified code it replaced, because verification makes aggressive optimizations (hand-tuned asm, specialization, superoptimization) safe to ship: HACL* in Firefox (+27% Curve25519), Fiat Crypto in BoringSSL, AWS-LC verified PQC asm (1.5-2.8x over C), AWS AuthV2 (65% to 3x), Atmosphere matching seL4 and beating Linux on driver paths; Rattle's verified zlib (1.5x libdeflate) fits this pattern.

### Cited Findings
- EverCrypt: performance "matches or exceeds the best unverified implementations." ([EverCrypt paper](https://www.microsoft.com/en-us/research/uploads/prod/2019/10/evercrypt.pdf))
- Firefox 77: ~27% Curve25519 speedup from new HACL* code (vs prior Firefox code, not vs OpenSSL). ([Mozilla](https://blog.mozilla.org/security/2020/07/06/performance-improvements-via-formally-verified-cryptography-in-firefox/))
- Fiat Crypto field arithmetic replaced hand-specialized code in BoringSSL. ([Fiat Crypto paper](https://dspace.mit.edu/bitstream/handle/1721.1/131080/fiat-crypto.pdf))
- AWS-LC/mlkem-native: SLOTHY-optimized, HOL Light-verified asm 2.08-2.78x faster on Graviton and 1.5-2.0x on x86 versus C. ([HCSS 2026 slides](https://www.sos-vo.org/system/files/2026-05/hcss2026-dkostic%20%281%29.pdf))
- AWS AuthV2 (Dafny): threefold (ICSE talk page) or 65% (re:Inforce 2024) improvement over the Java engine it replaced. ([ICSE 2025](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/119/Formally-Verified-Cloud-Scale-Authorization); [paper](https://cdn.amazon.science/bb/40/22ac44f84f6d8eb625ac9666a00f/formally-verified-cloud-scale-authorization.pdf))
- Atmosphere: page map 1,984 vs 2,650 cycles (seL4); IPC parity; ixgbe line rate where Linux syscall path gets 0.89 Mpps. ([Atmosphere](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Counterpoint: CompCert output is roughly GCC -O1 quality, i.e. slower than production compilers. ([compcert.org](https://compcert.org/)) (background)

### Inferences
- Wins come where the verified artifact controls the bytes (asm or a verified optimizing backend) and the comparison target is portable C or a managed-language implementation. Losses come where the verified compiler is less aggressive than GCC/LLVM (CompCert). Rattle's verified optimizing backend plus verified inline asm is designed to land in the "win" column, which strengthens the case for SIMD-heavy decoders/codecs.
- Note baseline caveats: many "faster" claims compare against the replaced code, not the fastest unverified alternative.

### Gaps
- No current head-to-head benchmark of HACL*/EverCrypt vs OpenSSL with assembly enabled was found.
- AuthV2's two speedup figures are unreconciled.

## Q5. What does "verified down to the bytes" enable that Rust alone does not?

### Takeaway
Rust gives memory safety outside `unsafe` with a trusted compiler; verification to bytes adds functional correctness, removes rustc/LLVM and hand-written asm from the TCB, and makes SIMD/asm fast paths provably safe, which is exactly where Rust codecs today fall back to `unsafe` or C.

### Cited Findings
- Even Verus-verified Rust kernels trust rustc code generation, ~172 lines of asm, and ~3K lines of trusted Rust primitives. ([Atmosphere §5](https://mars-research.github.io/doc/2025-sosp-atmo.pdf), fetched)
- Bugs in verified compilers concentrated in the unverified asm-printing stage. ([CompCert TCB study](https://arxiv.org/pdf/2201.10280))
- AWS-LC's assurance for PQC requires two tools (CBMC on C, HOL Light on asm) with trusted glue between them; proofs cover constant-time as well as functional correctness. ([HCSS 2026 slides](https://www.sos-vo.org/system/files/2026-05/hcss2026-dkostic%20%281%29.pdf))
- Microsoft's SymCrypt route verifies Rust at the MIR level via Aeneas/Lean and still trusts rustc (and Eurydice for C output). ([MSR SymCrypt blog](https://microsoft.com/en-us/research/blog/verifying-rust-cryptography-in-symcrypt-from-standards-to-code))
- Rust in Android cut memory-safety vulnerability density ~1000x but memory-safety bugs are still nonzero, and Rust does not address logic bugs. ([Google, Nov 2025](https://blog.google/security/rust-in-android-move-fast-fix-things/))

### Inferences
- Concrete deltas over Rust: (1) functional correctness against an RFC/standard spec (no wrong output, no logic bugs on verified paths); (2) no `unsafe` escape hatch needed for SIMD/asm hot loops, since inline asm is verified; (3) no trust in LLVM optimizations (LLVM miscompilations are a recurring Rust soundness-issue source); (4) deadlock freedom via leveled mutexes; (5) machine-checkable evidence for certification regimes (FIPS, DO-178C, Common Criteria) and for differential replacement of C libraries without a test-only argument.
- Rattle's trusted front end (source to MIR) is roughly the same trust position as Aeneas-on-MIR and Verus, so "to the bytes" is about the back half (MIR to x86 bytes), where CompCert's and Atmosphere's TCB items live.

### Gaps
- No public statistic found on LLVM miscompilation bugs affecting Rust in 2025-2026.

## Q6. 2025-2026 developments in AI-assisted proof writing and verified code generation

### Takeaway
LLM provers reached IMO gold-level formal proofs in Lean in 2025 and agentic systems can complete most proof obligations in real Verus systems codebases, but end-to-end verified code generation is bottlenecked on writing faithful specifications and full proofs: VERINA reports 4.9% proof success and VeriBench finds generated theorems rarely match intended ones. Proof effort is falling fast, specification effort is not.

### Cited Findings
- AlphaProof (DeepMind, Nature, 12 Nov 2025): RL-trained Lean prover; solved 3 of 5 non-geometry IMO 2024 problems including the hardest; with AlphaGeometry, silver-medal level; ~80M auto-formalized statements in training. ([Google Research publication page](https://research.google/pubs/olympiad-level-formal-mathematical-reasoning-with-reinforcement-learning/); [Nature Asia press release](https://www.natureasia.com/en/info/press-releases/detail/9147))
- Harmonic's Aristotle: gold-medal-equivalent at IMO 2025 with formal Lean solutions to 5 of 6 problems, no sorry/unsound axioms (preprint, Oct 2025). ([arXiv 2510.01346](https://arxiv.org/abs/2510.01346))
- ByteDance Seed-Prover: fully proved 5 of 6 IMO 2025 problems in Lean (with Seed-Geometry). ([arXiv 2507.23726](https://www.arxiv.org/abs/2507.23726))
- AutoVerus (OOPSLA, rev. Aug 2025): 137/150 (91.3%) on its own small-program Verus benchmark. ([arXiv 2409.13082](https://arxiv.org/abs/2409.13082v3))
- VeruSAGE-Bench (Microsoft, Dec 2025): 849 proof tasks from eight real Verus-verified systems; best LLM-agent combination completed >80% of tasks; AutoVerus scored ~20% overall (6-34% per project). ([arXiv 2512.18436](https://arxiv.org/pdf/2512.18436); [MSR VeruSAGE publication](https://www.microsoft.com/en-us/research/publication/verusage-a-study-of-agent-based-verification-for-rust-systems/))
- VERINA (ICLR 2026): 189 Lean code/spec/proof tasks; best model (o3) 72.6% code correctness, 52.3% spec soundness+completeness, 4.9% proof success (single trial). ([arXiv 2505.23135](https://arxiv.org/pdf/2505.23135); [ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/hash/41b8c80f9113b9f8e2e129447221682a-Abstract-Conference.html))
- VeriBench (NeurIPS 2026 submission): a "theorem-equivalence gap": agents produce Lean files that typecheck but state theorems that fail to cover the human gold theorems (equivalence scores at most ~0.156); pure prover-LLM hybrids (DeepSeek-Prover, Goedel) fail to produce internally consistent files. ([VeriBench PDF](https://cs.stanford.edu/people/brando9/professional_documents/papers/NeurIPS_2026_VeriBench.pdf))
- Microsoft's SymCrypt verification paper (arXiv 2609.15648, 2026) explicitly frames scaling crypto verification with Aeneas, Rust and Lean. ([arXiv 2609.15648](https://arxiv.org/pdf/2609.15648))
- Further 2026 preprints exist on scaling Lean proving for real-world code verification and auditing verified code generation (arXiv 2610.38174, 2605.23772, KVerus 2605.03822) but I could only see reference lists, not results. ([2610.38174](https://arxiv.org/pdf/2610.38174); [2605.23772](https://arxiv.org/pdf/2605.23772); [KVerus 2605.03822](https://arxiv.org/pdf/2605.03822))

### Inferences
- For Rattle, AI shifts the cost curve toward Atmosphere-style ratios or lower for proofs, so the binding constraint becomes human-auditable specifications. Components with an existing authoritative, executable reference spec (RFCs with test vectors, NIST FIPS, DEFLATE/zlib format, WebP/PNG format specs, the existing C implementation as a differential oracle) are therefore the cheapest to verify with AI help, reinforcing the choice of decoders, codecs, and crypto.
- The VeriBench "typechecks but proves the wrong theorem" result argues for Microsoft-style specs that track the standard line by line and for differential testing against the incumbent C library, even when proofs exist.

### Gaps
- DeepSeek-Prover-V2 (2025) numbers and any 2026 IMO formal results were not retrieved this session.
- No source found on LLM-written proofs in a dependent-type systems language comparable to AnTT/Rattle.
