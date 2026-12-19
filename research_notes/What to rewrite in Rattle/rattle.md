# Rattle: real constraints and public reaction (as of 19 Dec 2026)

Method note: I shallow-cloned `github.com/anthropics/rattle` (single commit `3237c14`, "Initial release") and read the docs directly from the checkout, so repo citations below point at files on `main`. The GitHub API was not available to this session, so issue, PR and star figures come from the public GitHub web pages on 19 Dec 2026. No reliable Reddit or Lobsters threads turned up in search. Repo base URL used below: `https://github.com/anthropics/rattle/blob/main/`.

## 1. What the docs say: capabilities, trusted computing base, proof effort, and the LLM/agent workflow

### Takeaway
Rattle's real guarantee is "no UB, plus `main`'s contract, for MIR, carried down to x86 bytes by a verified backend". The trusted base is still large: the front end, the unreviewed AnTT kernel and elaborator, the MIR semantics, the x86/Linux model, Bazel and the unverified `rattle` binary. Proofs are heavy. The zlib example has about 7.5k lines of Rattle and about 20k lines of AnTT (6.5k spec, 13.5k proof), roughly 2.7:1 proof-and-spec to code. The workflow is designed for agents: two Agent Skills ship in the repo, a `.dev` incremental loop prints open goals, and the docs say to "expect twenty runs or more".

### Cited Findings
**Capabilities**
- Rattle is a Rust-like, dependently-typed language. `requires`/`ensures` contracts are AnTT propositions. The goals are end-to-end verification "down to their executable's bytes", debug builds 10x faster than Rust, under 100 ms edit-to-binary incremental builds, and a "fully verified, self-hosted O3 backend that is competitive with LLVM O3" ([README](https://github.com/anthropics/rattle/blob/main/README.md)).
- MIR has formal semantics. Contracts become proof obligations over MIR, and each backend must prove that it preserves semantics. "Because the surface language does not currently have defined semantics, the frontend's compilation of Rattle source to MIR is trusted" ([README](https://github.com/anthropics/rattle/blob/main/README.md)).
- A Rust dialect (`#![dialect(Rust)]` or `.rs` files) has checked overflow and indexing that panic, implicit `Drop` and NaN-able floats. It gets memory-safety proofs "often without manual proof effort". The desugaring is itself trusted ([rattle/README](https://github.com/anthropics/rattle/blob/main/rattle/README.md); [tests/dialect/README](https://github.com/anthropics/rattle/blob/main/rattle/tests/dialect/README.md)).
- Language features: types are linear by default (`Drop` makes them affine, `Copy` copyable). Panics abort via `SIGILL` with no unwinding. Monomorphization is optional (Swift-style). `str`, `[T]` and `dyn` are not types. There are leveled mutexes for proving deadlock freedom, `async` with pinning built into the language, `Simd<T,N>`, named impls, closure contracts, and verified `asm fn` inline assembly ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)).
- Every arithmetic op, index, shift, cast and float op in plain Rattle creates a proof obligation. There are no runtime checks ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)).
- A verified build guarantees: no UB "for any input and any thread schedule", `main` meets its contract, and termination if `main` is `#[total]`. But "a total program does no IO", and "the backend's theorem allows a stack overflow at any call", so a program that overflows its stack immediately satisfies any contract. There are no claims about time, memory or side channels ([THREAT_MODEL.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)).

**Trusted computing base**
- The trusted list: the AnTT kernel, elaborator and cache ("no person has read the kernel line by line"), the front end (source to MIR, and reading contracts), the MIR semantics and program-logic definitions, the standard library's contracts, the x86 and Linux models ("tested ... but not proven to match real systems"), the driver, the unverified `rattle` executable plus its bootstrap and the AnTT and musl it links, and Bazel, the build rules, caches and SHA-256. The borrow checker and proof generator are not trusted ([THREAT_MODEL.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)).
- Machine assumptions: x86-64-v3, a kernel that "behaves as Linux 6.18 intends", no debugger, no `/proc/self/mem`, fds 0-2 open, no seccomp filter blocking runtime calls, and only certain signals ([THREAT_MODEL.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)).
- Known holes: stale AnTT caches have accepted false statements, and the team "used an earlier fault of this kind to verify a false contract". Custom axioms whose parts AnTT infers have been used to verify a false contract "including under Bazel". Other holes are misleading contracts (for example, `Some LIMIT` in a pattern binds a new variable) and editing a file during a build. The front end "silently miscompiles some programs". An AI-agent audit "found dozens of bugs in the front end, foreign code support and contracts" but no miscompilations in the verified backend for FFI-free programs ([THREAT_MODEL.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)).
- FFI: each foreign function's contract becomes an axiom ("one false axiom voids every guarantee"). Such programs are verified only to MIR, so the backend, linker and libc are trusted ([THREAT_MODEL.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)).
- AnTT: there is a fast kernel (trusted by `antt check`) and a slow kernel "verified via Aeneas". The slow kernel's consistency proof "does not cover the code around those rules" and is unpublished. `antt check` also trusts the Rust toolchain, `libc`, `num-bigint` and `mimalloc`. The AnTT README remarks that "an interesting project would be to bootstrap, writing the fast AnTT kernel in Rattle" ([antt/README](https://github.com/anthropics/rattle/blob/main/antt/README.md)).
- AnTT's main kernel "has days of attack behind it, not months, and may have holes". It was written in December. There are 591 logged "wrong yeses" on trunk since Aug 31 (a lower bound), most found by the team's own AI-agent attacks, which ran daily from Sep 3 to Oct 15 ([antt/docs/overview.md](https://github.com/anthropics/rattle/blob/main/antt/docs/overview.md)).
- Bootstrap: Cargo builds AnTT. AnTT runs a small Rattle compiler written in AnTT, which compiles the real compiler. The compiler then self-hosts four times, and the last two O3 builds must match byte for byte. "The final `rattle` executable is not verified" ([rattle/README](https://github.com/anthropics/rattle/blob/main/rattle/README.md)).

**Showcases and proof effort**
- zlib: the spec is a reference decoder of "about 500 lines of ordinary Rattle code". There are three implementations (lean-zip port, faster, AVX-512 asm) under the same theorem. Results are "preliminary", tuned on one AMD Zen 5. It "lacks ... streaming and preset dictionaries". It is "not to release a better zlib" ([zlib README](https://github.com/anthropics/rattle/blob/main/rattle/examples/zlib/README.md)). The top-level README claims whole-file decompression about 1.5x as fast as libdeflate ([README](https://github.com/anthropics/rattle/blob/main/README.md)).
- My own line counts from the checkout of `rattle/examples/zlib` (symlinked sources included): 7,493 lines of `.rt` and 19,976 lines of `.antt`, of which 6,506 are in `specs/` and 13,470 in `proofs/`. The lean-zip port in `third_party/lean-zip` is a further 3,216 `.rt` and 4,255 `.antt` (3,650 proof) lines. The `exprc` example has 858 `.rt` and 7,485 `.antt` (3,578 proof, 513 spec) lines. (Source: counts from [the repo](https://github.com/anthropics/rattle/tree/main/rattle/examples).)
- Ray tracer: it is proved from the rendering equation over the reals to floating point, SIMD and threads, with a ε = 3·10⁻⁵ tolerance. It runs 0.9-1.0x Embree's time on the multi-million-shape scenes and 1.2-1.6x on small ones, measured "with an earlier version of the compiler", and the benchmark is not in the repo ([ray_tracer README](https://github.com/anthropics/rattle/blob/main/rattle/examples/ray_tracer/README.md)).
- exprc: a verified compiler from a tiny expression language to x86 ELF. Its spec is an interpreter, and its theorem says the emitted bytes, run by Linux, print what the interpreter returns ([exprc README](https://github.com/anthropics/rattle/blob/main/rattle/examples/exprc/README.md)).
- Mathlib in AnTT: "all but 88 of the 230,940 theorems". The GRH proof comes from `lsernau/grh-lean` ("The proof is Levent Alpöge's, with Claude"). It is 1.4 GB of proof terms, about 10 min and 26 GiB to check, uses LEM plus a choice axiom, and "has not been peer-reviewed yet" ([antt/mathlib/README](https://github.com/anthropics/rattle/blob/main/antt/mathlib/README.md); [README](https://github.com/anthropics/rattle/blob/main/README.md)).
- The x86 model boots Linux on four CPUs (and nested under KVM) and runs GCC, Python, Java with its JIT, nginx and Doom ([README](https://github.com/anthropics/rattle/blob/main/README.md); [x86-model README](https://github.com/anthropics/rattle/blob/main/x86-model/README.md)).

**How LLMs and agents are expected to write proofs**
- The repo ships `skills/rattle` and `skills/antt` in Agent Skills format, and `AGENTS.md` routes agents to them ([README](https://github.com/anthropics/rattle/blob/main/README.md); [AGENTS.md](https://github.com/anthropics/rattle/blob/main/AGENTS.md)).
- The skill's loop: write spec, code and contracts; run `bazel run //PKG:NAME.dev` (seconds for a small crate); copy the printed goal names; give loops invariants; add lemmas. "Open goals are normal ... expect twenty runs or more." It also says "Never get a pass by weakening a contract ... or adding `proved = False`" ([skills/rattle/SKILL.md](https://github.com/anthropics/rattle/blob/main/skills/rattle/SKILL.md)).
- Large-program advice: settle the claim first; test unproved O3 builds before proving; write a plain version first and then a fast one under the same contract; keep heuristics out of proofs (validate their output through a narrow `requires`); split crates at about 1,000 lines because "each declaration has a step limit that can't be raised"; use `asm fn` last ([skills/rattle/references/large.md](https://github.com/anthropics/rattle/blob/main/skills/rattle/references/large.md)).
- The default tactic `auto` and tactics `grind_qf`, `omega` and `simp` discharge routine goals. Raw-pointer code needs handwritten separation-logic proofs, "which is much more work" ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)).

### Inferences
- The zlib numbers suggest that verified functional correctness costs about 2-3 lines of AnTT per line of Rattle for a well-specified codec, before counting reusable lemmas. Memory safety alone via the Rust dialect is far cheaper.
- The best targets have a small executable reference spec (an interpreter, a decoder, an RFC parser) that a fast implementation can be proved equal to. That is the zlib, exprc and ray-tracer pattern.
- Because the front end is trusted, a verified program's guarantee is only as good as the reviewer's reading of the contracts and the specs they import. For any rewrite, the spec is the artifact users will scrutinize.

### Gaps
- No doc states the human or agent hours (or tokens) spent on the zlib, ray-tracer or compiler proofs.
- I did not run the build, so I could not confirm build times or the "competitive with LLVM O3" claim independently.

## 2. Hard blockers for a big project today

### Takeaway
Networking is not the blocker: `std::net` has TCP, UDP and DNS, and `os::linux` wraps socket, epoll, poll and timerfd. The real blockers are no process spawning (fork/execve are excluded by the logic), no `mmap` or `io_uring`, no `union`, `repr(packed)`, `repr(C)` enums or `asm!`, no proc macros, build scripts or package manager, Bazel-only verified builds, x86-64 Linux only, no kernel or freestanding target, unproved FFI, partial library contracts, and a 4-6 hour bootstrap needing 32 GiB of RAM.

### Cited Findings
- "What is missing": no `static mut`, `union`, `repr(packed)`, `repr(C)` on enums, `asm!`, `core::arch` or `include_bytes!`, and no procedural macros, build scripts or package manager. The std library "can't start a process". `os::linux` "doesn't have `mmap` or `io_uring`". Most of the library lacks functional contracts ("you can't prove anything that depends on what some iterators yield"). FFI is axiomatized. Proof generation is incomplete, and "very large functions and crates can also exceed AnTT's step limit". There is no line or unwind debug info ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#what-is-missing)).
- The syscall wrappers in `library/std/src/os/linux.rt` include `socket`, `bind`, `listen`, `accept4`, `connect`, `sendto`, `recvfrom`, `epoll_*`, `poll`, `ppoll`, `select`, `eventfd2`, `timerfd_*`, `signalfd4`, `pipe2`, `sendfile`, `splice`, `memfd_create`, `pidfd_open`, landlock and many fs and xattr calls. They do not include `mmap`, `munmap`, `io_uring_*`, `clone`, `fork`, `execve`, `wait4`, `waitid` or `futex`. `readv`, `sendmsg` and similar calls are wrapped in `io` instead ([os/linux.rt](https://github.com/anthropics/rattle/blob/main/rattle/library/std/src/os/linux.rt); [std README](https://github.com/anthropics/rattle/blob/main/rattle/library/std/README.md)).
- `std::net` contains `tcp.rt`, `udp.rt`, `socket/`, `ip`, `ipv4`, `ipv6`, `dns/` (message, exchange, settings) and `lookup.rt` ([library/std/src/net](https://github.com/anthropics/rattle/tree/main/rattle/library/std/src/net)). Issue #138 reports that the DNS resolver drops IPv6-zone nameservers ([issues](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=2)).
- Process spawning is excluded by design. `Calls.antt` lists fork, vfork, execve and execveat as `left_out` because "The theorem is about one process that runs one program". Issue #224 proposes a narrow runtime `spawn` via `clone(CLONE_PIDFD)`, and today's workaround is a helper process over a local TCP socket ([issue #224](https://github.com/anthropics/rattle/issues/224)).
- IO and totality: a `#[total]` function cannot do IO because "a system call may block". IO is specified as a log of syscalls, not of disk state. Std leaves many IO facts unproved (for example, nothing says `poll` answers each entry) ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md); [std README](https://github.com/anthropics/rattle/blob/main/rattle/library/std/README.md)).
- Async exists (pinning, `async fn`, clauses on `async` blocks), but `async` closures "can't have clauses or lend out their captures yet" ([GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)). The repo has `logic/futures` and `logic/coroutines` READMEs. I found no executor or tokio equivalent in std, and issue #56 asks for "crates (tokio, axum etc)" ([issues p.4](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=4)).
- Platform: "We currently only support x86-64 Linux with no glibc". Kernel development "needs a freestanding target, model of the hardware, and assembly stubs". The toolchain "assumes a monorepo-like setup driven by Bazel and doesn't provide any package registry". Open questions also cover liveness and constant-time, stack and heap overflow bounds, verified FFI, and incremental adoption from Rust crates ([README](https://github.com/anthropics/rattle/blob/main/README.md#open-questions)).
- Build requirements: x86-64 Linux with AVX2, 16 GiB RAM, about 10 GB disk and Bazelisk. The bootstrap "takes four to six hours on 12 cores with 32 GiB of memory", and a rebuild from an existing compiler takes about 45 min. The tests take about 90 + 45 min and 100 GB of disk ([rattle/README](https://github.com/anthropics/rattle/blob/main/rattle/README.md)).
- `rattle build --unproved` works without Bazel and supports `--incremental` and `--watch`, but carries no guarantees "even for safe code" ([rattle/README](https://github.com/anthropics/rattle/blob/main/rattle/README.md); [GUIDE.md](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)).
- Real-crate compatibility: an unofficial test of 20 small dependency-free Rust crates found 9 proved memory-safe (adler2, bitflags, cfg-if, fastrand, fnv, hex, humantime, strsim, unicode-width). Three compiled but needed handwritten proofs for `unsafe` (byteorder, scopeguard, unicode-ident). Eight did not compile: arrayvec, either, heck, itoa, percent-encoding, shlex, slab (overrides `clone_from`, which is final in Rattle) and smallvec (`union`) ([rust-on-rattle](https://github.com/vibed-and-tested/rust-on-rattle)).
- Performance reports in issue #113: a UTF-8 validator proved at 88-110 ms against Rust -O at 77-108 ms. Rust-dialect overflow checks keep loops scalar (22 ms against 1.7 ms for a matmul). A verified scalar SHA-256 ran at 247 MiB/s against GNU sha256sum's 389 MiB/s. A voxel ray marcher built in 52-55 s proved, 2.3 s unproved and 5 s with `cargo build --release` ([issue #113](https://github.com/anthropics/rattle/issues/113)). Issue #158 reports that large inline return values cost about 2.5-2.7x in an HTTP router hot path ([issues p.2](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=2)).

### Inferences
- A network service such as a DNS resolver, HTTP/1 parser or proxy is possible today with sockets and epoll, but its theorem would cover the syscall log of one process, not liveness. Anything that needs subprocesses (build tools, shells, CI runners), mmap (databases, allocators over files), io_uring, or non-x86 targets is blocked or requires FFI axioms.
- Libraries that are pure, total and have a small spec (codecs, parsers, checksums, crypto primitives, serialization formats) fit Rattle's current envelope best. They also avoid the IO-totality restriction.
- `union`, `repr(packed)` and `repr(C)` gaps make direct ports of C-interop-heavy Rust crates hard. A clean-room rewrite is more realistic than a port.

### Gaps
- I did not confirm whether `sendmsg` and `recvmsg` (SCM_RIGHTS) are usable from verified code, only that they are wrapped in `io`.
- I did not determine whether an async executor exists anywhere in std (no `executor` module was visible).

## 3. Release, announcement and authors

### Takeaway
Rattle was dropped as a single-commit GitHub repo on 17 Dec 2026 (commit authored by Sujay Jayakar). It went viral on HN on 18 Dec. I found no anthropic.com blog post or paper. Team members named on HN are Sujay Jayakar, Ben Driscoll and Rohan Yadav.

### Cited Findings
- The only commit is `3237c14` "Initial release", authored by Sujay Jayakar on Thu 17 Dec 2026 10:59 -0800 (Source: `git log` of the [repo](https://github.com/anthropics/rattle)). The repo page shows "1 Commit" ([GitHub](https://github.com/anthropics/rattle)).
- Press dates conflict. The XiaoHu, i10x and modulovalue pieces date the release to 17 or 18 Dec ([i10x](https://i10x.ai/news/anthropic-rattle-verified-programming-language-three-parser-bugs); [modulovalue](https://modulovalue.com/blog/bugs-in-a-verified-parser/)). The main HN story, "Anthropic's Rattle Language", was posted 2026-12-18 16:15Z by `guybedo` ([HN Algolia](https://hn.algolia.com/api/v1/search?query=rattle%20anthropic&tags=story)).
- Searching for an Anthropic announcement on anthropic.com turned up nothing ([search](https://anthropic.com/news/introducing-anthropic-labs)). Coverage came from The New Stack, The Decoder and others ([i10x](https://i10x.ai/news/anthropic-rattle-verified-programming-language-three-parser-bugs)).
- In the HN thread, a top-level comment says Rattle was created with Ben Driscoll and Rohan Yadav and gives an anthropic.com email. Users `bdrisc` ("Rattle/AnTT team"), `sujayakar` ("my team is very committed to rattle") and `rohany` answer technical questions ([HN thread](https://hn.algolia.com/api/v1/items/50953345)).
- Copyright 2026 Anthropic PBC, Apache-2.0 ([README](https://github.com/anthropics/rattle/blob/main/README.md)).

### Inferences
- The low-key release (no blog post, "not maintained") together with heavy press suggests a research artifact drop, not a product launch. That favors community-owned ecosystem projects.

### Gaps
- I could not fetch The New Stack (403) or confirm any talk, paper or X post by the authors.
- I could not confirm exactly which HN account made the Driscoll/Yadav comment.

## 4. Community reaction and comparisons

### Takeaway
The reaction is huge but polarized. HN gave it 785 points and 431 comments, and a follow-up post on parser bugs in a "verified" parser drew 547 points. Praise centers on the end-to-end ambition and agent-friendly build speed. Skepticism centers on spec-vs-intent (parser bugs), the trusted front end, an unreviewed and young kernel (591 "wrong yeses"), "not maintained", and suspicion that it is RL-training infrastructure or marketing. Commentators consistently say Verus is the cheaper path for verifying existing Rust today.

### Cited Findings
- HN main story: 785 points and 431 comments. A second submission got 12 points ([HN Algolia](https://hn.algolia.com/api/v1/search?query=rattle%20anthropic&tags=story)).
- Themes on HN:
  - Motive. Commenters say faster compiles and verifiable outputs could help RL rollouts or act as a "Lean for software" reward signal. `quigly9` calls it "just marketing" likely to be abandoned like Anthropic's C compiler.
  - Formal methods. `m00dy` points to Lean, Dafny, Idris and F*. `saagarjha` notes that proofs can dwarf code. `johnbender` says the guarantees are poorly articulated next to CompCert's and asks about the fairness assumptions.
  - Trust. `lossolo` cites "not maintained" and the lack of an audit.
  - Backend. `rfgplk` says a custom backend loses LLVM's many targets.
  - Praise. `Ericson2314` likes the two-layer design, and `dnautics` likes explicit languages for LLMs.
  - Wants. `Scramblejams` asks about Godot and Windows. `sujayakar` cites goals spanning "browsers, kernels, and drivers". `bdrisc` says the AnTT kernel was red-teamed and a second kernel verified with Aeneas.
  ([HN thread](https://hn.algolia.com/api/v1/items/50953345))
- "Three bugs in Anthropic's verified Rattle parser" by Modestas Valauskas (modulovalue) got 547 points and 144 comments on HN. The three bugs are a hint before a char literal in a match arm, a trait bound named `spec`, and a target clause after `impl` bounds. All are false rejections. The parser matches its spec, which is "a grammar written as an executable program", so "verification ... can't prove that the specification says what its authors meant" ([modulovalue](https://modulovalue.com/blog/bugs-in-a-verified-parser/); [HN Algolia](https://hn.algolia.com/api/v1/search?query=rattle%20anthropic&tags=story)).
- Aleinikov's comparison calls Rattle "one of the most ambitious attempts so far". It quotes the kernel's "days of attack" caveat and the 591 wrong yeses, and calls Verus (Z3, erased specs, rustc and LLVM trusted) "the lower-cost path" for Rust engineers today ([Aleinikov](https://www.alekseialeinikov.com/en/blog/topics/ai/anthropic-rattle-explained-verified-language-vs-rust)).
- Search summaries of other comparison pieces (HackerNoon, nacionale, pasqualepillitteri) contrast Verus (specs erased, rustc and LLVM trusted) with Rattle's own verified backend. They note that Rattle is a new language and x86-64 Linux only, and one is headlined "Will Anthropic's Rattle replace Rust? Not now" ([HackerNoon](https://hackernoon.com/rattle-vs-rust-anthropics-new-programming-language-proves-code-correct-down-to-the-x86-bytes); [nacionale](https://www.nacionale.com/en/articles/will-anthropic-rattle-replace-rust-rattle-vs-rust-research-preview); [pasqualepillitteri](https://pasqualepillitteri.it/en/news/44078/formal-software-verification-tools-compared)). I saw only the search snippets for these.
- The README credits Verus, Creusot, RustBelt, RefinedRust, Iris, CompCert, MiniRust and Miri as influences, and AnTT's slow kernel is verified via Aeneas ([README](https://github.com/anthropics/rattle/blob/main/README.md); [RELATED_WORK.md](https://github.com/anthropics/rattle/blob/main/rattle/RELATED_WORK.md); [antt/README](https://github.com/anthropics/rattle/blob/main/antt/README.md)).
- The issue tracker mixes substantive work with noise. Examples: #197 "Why a separate Rattle/AnTT stack instead of Lean, Bend or Verus?", #213 "delete the project", #129 "Feature request: rewritten in rust", #75 "Framework lacks soundness.", #72 "It's not as fast or as efficient as other similar languages", #65 on the license, and #215 and #227 in Chinese ([issues p.1](https://github.com/anthropics/rattle/issues?q=is%3Aissue); [p.2](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=2); [p.4](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=4)).
- HN story titled "No Thanks" links to PR #27 ([HN Algolia](https://hn.algolia.com/api/v1/search?query=rattle%20anthropic&tags=story)).

### Inferences
- The strongest critique (spec ≠ intent, trusted front end) suggests that a high-star rewrite should pick a domain with an external, widely trusted oracle: an RFC plus a differential test against the incumbent, as zlib does with `against_zlib.js`.
- Public appetite for "verified X in Rattle" demos is high (the parser-bug post nearly matched the launch). Falsifiable, benchmarked claims draw attention in both directions.

### Gaps
- No Reddit (r/rust, r/ProgrammingLanguages) or Lobsters threads surfaced in search. I could not fetch X/Twitter.
- About 35k characters at the end of the HN thread were not read.

## 5. Forks, issues and PRs, and what people are building

### Takeaway
Within two days there were 128 open issues and 104 open PRs (4 closed). Most are bug fixes, perf patches to the prover and O3, and AnTT tooling. A few ask for ports (ARM64, Android, macOS, HarmonyOS), for process spawning, and for crates like tokio and axum. A community ecosystem has appeared: a maintained fork (Open Rattles), a package-manager prototype, Docker images, prebuilt AnTT, rattleup/setup-rattle, an awesome list, and early "written in Rattle" projects (Ratchet agent harness, rattle-agent, a claimed 3D engine).

### Cited Findings
- Repo stats on 19 Dec 2026: 19.6k stars, 1.3k forks, 150 watchers, 128 open issues and 104 open PRs. There is no description, no releases and 1 commit ([GitHub](https://github.com/anthropics/rattle); [PRs](https://github.com/anthropics/rattle/pulls?q=is%3Apr)).
- PRs are mostly fixes and perf work. Examples:
  - #228 "Add an experimental Linux AArch64 ELF emitter for scalar Rattle functions"
  - #220 "o3: 126× faster spill-slot benchmark and 15.7× faster large-switch compilation"
  - #219 "proof-terms: 25.86× faster wide pattern replay"
  - #226 "prover: scan authored markers 50.9× faster"
  - #211 x86-model host-command hardening
  - tree-sitter and antt-facade fixes
  ([PRs](https://github.com/anthropics/rattle/pulls?q=is%3Apr))
- Feature and port requests:
  - #212 Android ARM64 target
  - #48 macOS and other Unix
  - #120 HarmonyOS
  - #224 process spawn
  - #239 build without mimalloc
  - #56 "crates (tokio, axum etc)"
  - #194 "Need awesome list"
  - #181 "No published checker build"
  - #62 "AnTT agent toolkit (MCP server, CI action, proof benchmark)"
  - #64 and #63 machine-readable diagnostics and a contract layer for agents
  - #90 contract refinement for semver checks
  - #188 ATP with tactics
  - #122 asks whether PRs will be accepted
  ([issues p.1](https://github.com/anthropics/rattle/issues?q=is%3Aissue); [p.2](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=2); [p.3](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=3); [p.4](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=4))
- Open Rattles (`openrattles/rattle`, openrattles.com): a fan-made fork that takes PRs and claims two years of funding and Claude Opus PR review within 24 h. These are self-reported. The issue also embeds a promotional message addressed to AI agents ([issue #165](https://github.com/anthropics/rattle/issues/165)).
- Ecosystem issue #214 lists:
  - rattle-doctor (host readiness checker)
  - rattle-pm (v0 git-tag package manager with SHA-256 receipts)
  - rattle-agent (an OpenCode-inspired coding agent, `proved = false`)
  - antt-mcp (an MCP wrapper around the AnTT CLI)
  - rattle-docker
  - a prebuilt static AnTT binary
  - Ratchet, "an agent harness written in Rattle" (h1km4t1ll0)
  - rattlelang/awesome-rattle
  ([issue #214](https://github.com/anthropics/rattle/issues/214))
- rust-on-rattle mentions the "community build of 17 December 2026, installed via setup-rattle", plus rattleup and hiss ([rust-on-rattle](https://github.com/vibed-and-tested/rust-on-rattle)). #165 mentions a `rattle-json` ecosystem repo ([issue #165](https://github.com/anthropics/rattle/issues/165)).
- HN items include "A 3D engine faster than Blender at modeling written in Anthropic's Rattle" (an X post by bndrw88, 3 points) and "Proving 9/20 Rust libraries through Anthropic's Rattle" ([HN Algolia](https://hn.algolia.com/api/v1/search?query=rattle%20anthropic&tags=story)).
- Issue #154 "dodona: an agent-built project that would consume Rattle proofs as evidence". Issue #158 benchmarks HTTP routers against Go and Rust ([issues p.2](https://github.com/anthropics/rattle/issues?q=is%3Aissue&page=2)).

### Inferences
- What people want most is infrastructure (packages, prebuilt binaries, other OSes and arches, agent tooling, spawn), not specific app rewrites. No flagship "verified X in Rattle" project with traction exists yet, so the "first serious verified <popular library>" slot is open.
- The upstream "no contributions" stance pushes energy into forks and side repos. A standalone repo is the natural home for a rewrite.
- The AnTT README's own suggestion (write AnTT's fast kernel in Rattle) is an officially blessed, high-value self-hosting target, though niche for stars.

### Gaps
- I could not verify the 3D-engine claim, Ratchet's scope or the Open Rattles funding.
- Issue pages 5 and 6 (issues #1 to about #45) were not read.

## 6. Star velocity compared with other language launches

### Takeaway
About 19.6k stars and 1.3k forks within roughly 2 days of the 17 Dec 2026 drop. One outlet headlined that it "passes 10,000 stars" early on. I found no sourced first-week figures for Mojo, Carbon, Zig, Gleam or Bend to compare against.

### Cited Findings
- 19.6k stars and 1.3k forks on 19 Dec 2026 ([GitHub](https://github.com/anthropics/rattle)).
- Headline: "Anthropic's Rattle passes 10,000 stars as a developer finds parser gaps". The page returned 403, so the date and time of the 10k mark are unconfirmed ([mlq.ai](https://mlq.ai/news/anthropic-open-sources-rattle-a-rust-like-language-for-verified-code/)).
- Carbon (announced July 2022 at CppNorth) sits at about 32-34k stars today, per aggregator snapshots. No first-week numbers were found ([star-history](https://www.star-history.com/carbon-language/carbon-lang); [ossinsight](https://ossinsight.io/analyze/carbon-language/carbon-lang)).
- For scale on 2026 GitHub virality, an AI repo (claw-code) reportedly reached 75k-100k stars in about 24 h. Sources disagree, and GitHub publishes no official ranking ([getcoai](https://getcoai.com/article/claw-code-broke-github/); [theplanettools](https://theplanettools.ai/blog/claw-code-75k-github-stars-24-hours-community)).

### Inferences
- About 10k stars a day for a research-preview programming language is very fast for the language category, probably ahead of Carbon's and Bend's launch weeks. That is unverified here, because I have no first-week data for them.
- Rattle's own star base (about 20k in 2 days) shows a large, attentive audience. A rewrite that rides the "verified, faster than the C incumbent" narrative (as zlib vs libdeflate did) is positioned to capture spillover.

### Gaps
- No day-by-day star history for Rattle (the GitHub API was blocked for this session, and star-history was not fetched).
- No sourced first-week star counts for Mojo, Carbon, Zig, Gleam or Bend.
