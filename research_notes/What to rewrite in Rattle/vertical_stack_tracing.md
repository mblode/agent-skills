# Vertically integrated "whole stack in one codebase" systems and end-to-end request tracing (precedents for a 7-layer Rattle monorepo)

Scope note: researched 2026-12-19, with a 15-tool-call budget. Findings with a cited URL were checked this session. Claims marked "[unverified, prior knowledge]" come from background knowledge and were not re-checked this session. Treat them as leads, not citable facts. Several requested sub-topics (Plan 9, Jane Street's OCaml stack, Urbit, Fuchsia, Bun, Redpanda, io_uring, edge DBs, CRDT sync engines, Nova and Boa, zero-copy serialization, verified parsers in browsers) got no dedicated search. They are listed under Gaps.

## Unikernels and library OSes: results, and why adoption stayed niche

### Takeaway
Unikernels show real, peer-reviewed gains: Unikraft runs nginx/Redis/SQLite 1.7x to 2.7x faster than Linux guests, boots in milliseconds and builds ~1 MB images. Adoption stayed niche mainly because of operations: debugging and observability tooling was missing, there was no way to update in place, and deployment tooling was immature. Performance was never the blocker. A verified single-language stack inherits that operability problem unless it builds tracing and debugging in from day one.

### Cited Findings
- Unikraft ("Unikraft: Fast, Specialized Unikernels the Easy Way", Kuenzer et al., EuroSys 2021) won the Best Paper Award and received all three reproducibility badges. It reports 1.7x to 2.7x throughput gains over Linux guests for nginx, SQLite and Redis. Sources: [arXiv 2104.12721](https://arxiv.org/abs/2104.12721); [Unikraft blog, EuroSys 2021](https://unikraft.org/blog/2021-04-26-unikraft-at-eurosys)
- Versus other unikernels, Unikraft was ~50% faster than Lupine on QEMU/KVM for Redis and nginx, ~35% faster than OSv on Redis and ~25% faster on nginx. The nginx benchmark used wrk (14 threads, 30 connections, 612-byte static page, 1 minute). Sources: [arXiv 2104.12721](https://arxiv.org/abs/2104.12721); [Unikraft performance docs](https://unikraft.org/docs/concepts/performance)
- Boot time is dominated by the VMM: about 3 ms on Solo5/Firecracker, ~10 ms on QEMU microVM and ~40 ms on full QEMU. Guest-only boot ranges from tens of microseconds (no NIC) to hundreds of microseconds (one NIC). nginx images are ~1 MB and need <10 MB RAM. The paper versions disagree on the lower bound (2 ms vs 3 ms). Sources: [arXiv 2104.12721](https://arxiv.org/abs/2104.12721); [EuroSys slides](https://unikraft.org/assets/files/eurosys2021-slides.pdf)
- A 2019 security analysis says unikernel deployment is limited by "increased difficulty in debugging": standard tools like netstat and tcpdump are missing, and a running unikernel cannot be updated, only rebuilt and restarted. Sources: [A Security Perspective on Unikernels (arXiv 1911.06260)](https://arxiv.org/pdf/1911.06260)
- Hacker News discussion: "existing examples of Unikernels lack proper tracing and debugging support". A NanoVMs founder replied that Nanos supports strace, ftrace and gdb (vendor claim). Sources: [HN thread](https://news.ycombinator.com/item?id=37982137)
- Unikernel Linux (UKL) is the counter-approach: link the application into Linux itself, keeping the Linux ecosystem while getting some unikernel benefits. Sources: [UKL (arXiv 2206.00789)](https://arxiv.org/pdf/2206.00789)
- Other commonly cited adoption barriers: immature deployment tooling at scale and few developer tutorials. Sources: [Unzip.dev on unikernels](https://unzip.dev/0x005-unikernels/); [DevSecOps.fm #29](https://devsecops.fm/episodes/029-unikernels/)

### Inferences
- Lesson for Rattle: the unikernel performance thesis (specialisation, removing the syscall boundary, a single address space) has been proven repeatedly. The commercial failure mode was "a black box you can't introspect". A verified whole-stack monorepo should treat built-in tracing, debugging and introspection as a first-class layer, not an afterthought. This also argues for keeping Linux userspace as the initial target, as Rattle does today. The Linux process is exactly the place where existing tools (perf, gdb, rr, eBPF) still work.
- Rattle's open question on kernel/freestanding targets maps directly onto the unikernel design space. A freestanding Rattle target would be a "verified unikernel", and the Unikraft numbers give a concrete performance prize (~1.7x to 2.7x over a Linux guest for the same app).

### Gaps
- No 2025/2026 status report on MirageOS, IncludeOS, Hermit or OSv adoption was found. An aggregator (Grokipedia) claims Unikraft added a MirageOS backend in Nov 2025. That is unverified, so do not cite it.
- [unverified, prior knowledge] MirageOS (OCaml, Cambridge) has the most production use, e.g. inside Docker for Mac/Windows networking components and in Citrix/XenServer tooling. Hermit is a Rust unikernel. IncludeOS is C++. OSv targets running unmodified Linux binaries. NanoVMs/Nanos is a commercial, Linux-ABI-compatible unikernel.

## Vertically integrated companies and projects

### Takeaway
The strongest modern precedents are Oxide (custom Rust OS and debugger through rack-level control plane, built "mostly from scratch"), TigerBeetle (one Zig codebase with deterministic simulation of the whole cluster, faults included) and Seastar/ScyllaDB/Redpanda (shared-nothing, shard-per-core, optional userspace TCP). Their common pattern: own enough of the stack that the system can be simulated, replayed and debugged as one artifact.

### Cited Findings
- **Oxide Computer:** Hubris is Oxide's embedded OS for the controllers inside its sealed rack. It is written in Rust and MPL-licensed, and Humility is its companion debugger. Sources: [Oxide: Hubris and Humility](https://oxide.computer/blog/hubris-and-humility); [OSNews](https://www.osnews.com/story/134288/oxide-announces-hubris-os/)
- Oxide's stack uses Rust for the OS and backend services, plus a bhyve-based hypervisor, TypeScript (console) and CockroachDB. CTO Bryan Cantrill says achieving the goal meant building most of the hardware and software stack from scratch. Oxide shipped its first rack in mid-2023. Sources: [The New Stack](https://thenewstack.io/in-pursuit-of-a-superior-server-oxide-computer-ships-its-first-rack/); [Slashdot, Jul 2023](https://news.slashdot.org/story/23/07/29/192248)
- Hubris requires stacks to be sized manually per task, and calculating the maximum stack size has "proven tricky". When a stack overflow occurs, the task safely restarts (Oxide blog, Dec 2025). Sources: [Oxide: Cosmo SP](https://oxide.computer/blog/cosmo-sp)
- Oxide (Sep 2025) calls software update in an air-gapped, vertically integrated product a "wicked problem": "we cannot rely on the public cloud's hidden crutch of operators and runbooks". Two years after first ship, update was robust but not yet self-service. Sources: [Oxide: Systems software in the large](https://oxide.computer/blog/systems-software-in-the-large)
- **TigerBeetle:** the VOPR is a deterministic simulator. Runs are reproducible from a seed plus the git commit, so a failing run replays exactly. It injects packet drops, reordering, partitions and corrupted disk reads/writes, and compresses time. Non-deterministic storage and network are replaced with controllable versions, and time is simulated. Sources: [TigerBeetle docs: VOPR](https://docs.tigerbeetle.com/about/vopr); [TigerBeetle: Protocol-Aware DST (Aug 2026)](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst)
- TigerBeetle enforces static memory allocation. Sources: [Amplify Partners](https://www.amplifypartners.com/blog-posts/why-tigerbeetle-is-the-most-interesting-database-in-the-world); [TigerBeetle newsletter, Mar 2025](https://tigerbeetle.com/newsletters/2025-03-05-february-in-tigerland)
- TigerBeetle went through an independent Jepsen analysis (v0.16.11). Sources: [Jepsen: TigerBeetle 0.16.11](https://jepsen.io/analyses/tigerbeetle-0.16.11)
- TigerBeetle ran its whole distributed database plus simulator in the browser (2023). This shows that a single-codebase DST design is portable enough to demo anywhere. Sources: [TigerBeetle blog, Jul 2023](https://tigerbeetle.com/blog/2023-07-11-we-put-a-distributed-database-in-the-browser)
- **Seastar/ScyllaDB:** Seastar scales linearly with core count through shard-per-core, shared-nothing design. Cores have no locks or shared state and exchange async messages. Each shard owns its CPU, memory and network bandwidth. Sources: [ScyllaDB: Seastar (2015)](https://www.scylladb.com/2015/02/20/seastar/); [ScyllaDB: why shard-per-core matters (Oct 2024)](https://www.scylladb.com/2024/10/21/why-scylladbs-shard-per-core-architecture-matters/)
- Seastar has its own userspace TCP/IP stack on DPDK and also a POSIX stack over kernel sockets. The 2015 announcement attributed Scylla's "one million transactions per second per node" partly to the DPDK userspace stack. Sources: [DPDK dev list, Sep 2015](https://mails.dpdk.org/archives/dev/2015-September/023869.html); [Seastar GitHub](https://github.com/scylladb/seastar)
- Seastar's shared-nothing architecture underpins ScyllaDB, Redpanda and Ceph Crimson. A July 2026 ScyllaDB post describes an asymmetric io_uring backend and notes that one design option "would end up violating Seastar's shared-nothing philosophy and hurting performance". Sources: [ScyllaDB: asymmetric io_uring backend (Jul 2026)](https://www.scylladb.com/2026/07/22/asymmetric-io_uring-backend-seastar/)
- **Antithesis** commercialises whole-system determinism. Its deterministic hypervisor ("The Determinator") makes every run exactly replayable. It raised a $105M Series A led by Jane Street at a $525M post-money valuation (Dec 3, 2025). Named customers include Jane Street, MongoDB and Ethereum. Sources disagree on total funding. Sources: [PR Newswire, Dec 2025](https://tools.prnewswire.com/en-us/live/20823/release/20251203EN37581); [Sacra](https://sacra.com/c/antithesis/)
- **Server-driven web:** Datastar combines htmx- and Alpine-style functionality and is server-driven over SSE, with morph swaps by default. Elixir ports offer a LiveView-like API over SSE instead of WebSockets ("hypermedia over JSON"). The PhoenixDatastar package is now deprecated in favour of Dstar. Sources: [htmx essay: alternatives](https://four.htmx.org/essays/alternatives); [HN discussion](https://news.ycombinator.com/item?id=46835318); [PhoenixDatastar on Hex](https://hexdocs.pm/phoenix_datastar/readme.html); [StarView vs LiveView](https://hexdocs.pm/star_view/liveview_vs_star_view.html)

### Inferences
- The precedents split into two families that a Rattle stack could merge:
  1. "Own the runtime for determinism": TigerBeetle, Antithesis, FoundationDB-style DST.
  2. "Own the I/O path for performance": Seastar, DPDK, unikernels.
  No precedent found combines both with formal verification. The closest is Oxide's Rust-everywhere approach, which is memory-safe but not proven.
- Server-driven UI (LiveView, Datastar, htmx) is the natural frontend layer for a single-language stack. UI state lives on the server in the same language and same trace, and the "frontend" is a thin hypermedia or morph protocol. That shrinks the unverified browser-side surface to a small, specifiable diff-apply engine. This is likely more tractable than verifying a JS/WASM client framework.
- Oxide's "update is a wicked problem" lesson matters for a 7-layer monorepo. Owning everything means owning upgrades, migrations and rollbacks across all layers. A verified stack would need proofs (or at least checked invariants) across version transitions, not only within one build.

### Gaps
- No dedicated search was done on the following. [unverified, prior knowledge] items:
  - Jane Street: OCaml across trading, tooling and the web (Bonsai/Incr_dom) and its own build system (Dune) and monorepo.
  - Erlang/BEAM: one VM for networking, supervision, distribution and hot code load, plus LiveView on top.
  - Plan 9: everything is a file, the 9P protocol, a single-tree source distribution.
  - Smalltalk and Lisp machines: whole-image, inspect-anything environments.
  - Urbit: Nock/Hoon full stack, deterministic event-log OS.
  - Fuchsia: Zircon microkernel, FIDL, shipped on Nest Hub.
  - Bun: Zig single binary covering runtime, bundler, test runner and package manager. Acquired by Anthropic in Dec 2025 [unverified].
  - Redpanda: a Seastar-based Kafka replacement, C++, thread-per-core.
  - io_uring: the Linux async-I/O ring buffer and its security-driven restrictions at Google and in container runtimes.
- No 2026 confirmation of whether Seastar's DPDK path is still the production default. Treat the DPDK details as historical.

## End-to-end tracing state of the art, and what a single-language single-repo stack enables

### Takeaway
Today's tracing is retrofitted at boundaries. OpenTelemetry needs in-process instrumentation plus header propagation. eBPF auto-instrumentation (OBI/Beyla) is Linux-only, privileged, and blind to application semantics. Record/replay (rr, Pernosco) is per-process and slows recording by under 2x for low-parallelism workloads. Antithesis-style deterministic hypervisors replay whole systems but treat the software as a black box. A single-language verified monorepo could add three things polyglot tracing cannot:
- trace points as typed, compile-time artifacts
- deterministic replay of a whole request across all seven layers from one seed
- traces checked against the proof-level specification ("proof-carrying traces")

### Cited Findings
- OpenTelemetry eBPF Instrumentation (OBI, the donated Grafana Beyla approach) captures traces and metrics via eBPF probes "with minimal overhead" (not quantified). It still requires language agents or manual instrumentation for custom spans, application-specific attributes and business events. It cannot recover details not visible from eBPF observation points. It requires Linux 5.8+ (4.18 on RHEL) and admin privileges. Sources: [OpenTelemetry docs: OBI](https://opentelemetry.io/docs/zero-code/obi/)
- Beyla 1.3 context propagation: header injection worked only for Go programs. A language-agnostic "black-box" method works for any language but has acknowledged limitations. Sources: [Grafana: Beyla 1.3](https://grafana.com/blog/opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3?pg=blog)
- Known OBI correctness issue: child span timestamps earlier than parent timestamps (OpenShift 4.16, OBI v0.9/v0.10). This shows that inferring causality from outside the process is error-prone. Sources: [OpenTelemetry docs: OBI](https://opentelemetry.io/docs/zero-code/obi/)
- rr (Mozilla): recording and replay slowdown is under 2x on important workloads, but only "for applications that don't use much parallelism". Its key optimisation is in-process syscall interception that avoids ptrace context switches. It records and replays the userspace execution of a process group. Multi-process Firefox works (`rr ps`, `rr replay -p <pid>`). Sources: [Engineering Record and Replay for Deployability (arXiv 1705.05937)](https://arxiv.org/pdf/1705.05937.pdf); [Firefox docs: debugging with rr](https://firefox-source-docs.mozilla.org/contributing/debugging/debugging_firefox_with_rr.html)
- Pernosco is a cloud omniscient debugger built on rr: "instant access to the full details of any program state at any point in time". It can track a value back to its logical origin (dataflow). It supports C, C++, Rust and V8 JS on x86 Linux (2020 description), and added omniscient JS debugging in 2020. Sources: [O'Callahan: Pernosco demo](https://robert.ocallahan.org/2021/04/demoing-pernosco-omniscient-debugger.html); [O'Callahan: omniscient JS debugging](https://robert.ocallahan.org/2020/05/omniscient-js-debugging-in-pernosco.html)
- Coz causal profiling (Curtsinger and Berger, SOSP 2015) uses "virtual speedups" to predict the effect of optimising a line. Guided by Coz, the authors improved Memcached by 9% and SQLite by 25.6% ± 1.0%, and sped up six PARSEC apps by up to 68%, mostly with fewer than 10 changed lines. The real effects matched Coz's predictions. In SQLite, perf attributed only 0.15% of runtime to the three functions Coz flagged, and gprof segfaulted. Sources: [Coz paper (arXiv 1608.03676)](https://arxiv.org/pdf/1608.03676); [CACM research highlight](https://cacm.acm.org/research/coz); [Morning Paper summary](https://blog.acolyer.org/2015/10/14/coz-finding-code-that-counts-with-causal-profling/)
- TigerBeetle's VOPR shows that one codebase whose I/O and time sit behind controllable interfaces can be replayed exactly from (seed, commit). Sources: [TigerBeetle docs: VOPR](https://docs.tigerbeetle.com/about/vopr)
- Antithesis provides exact replay at the hypervisor level for arbitrary software. Sources: [PR Newswire, Dec 2025](https://tools.prnewswire.com/en-us/live/20823/release/20251203EN37581)

### Inferences
What a single-language, single-repo verified stack could enable that polyglot tracing cannot:
- **Compile-time trace points.** The NIC driver/TCP, TLS, HTTP, runtime scheduler, DB executor, framework and renderer would share one type system, so a request ID or span could be a linear or dependent-typed capability. The compiler could then prove that every effect performed on behalf of a request is attributed to it, with no dropped context. That fixes OTel's weakest point, context propagation across async and library boundaries. The Beyla Go-only limitation and the child-before-parent timestamp bug both show how fragile external inference is.
- **Whole-request deterministic replay.** TigerBeetle gets determinism by routing all nondeterminism (network, disk, clock) through injectable interfaces. In a monorepo where every layer is in-language, the whole request path down to Rattle's formal x86 + Linux process model could run in a simulator. A request would then be replayable from (seed, commit), NIC frame to SQL row to response bytes. That gives you rr/Pernosco-style omniscient debugging without rr's parallelism caveat, and Antithesis-style replay without treating the code as a black box.
- **Proof-carrying traces.** Traces could be checked against the same specifications the proofs use: a trace is a witness that a run conforms to the spec, or a counterexample pinpointing which layer's assumption broke. This is a natural use of Rattle's verified backend (proofs down to executable bytes).
- **Causal profiling across layers.** Coz-style virtual speedups need cooperative instrumentation at progress points. A unified runtime could place progress points at every layer boundary automatically, which answers "would a faster TLS record path improve p99 end to end?"
- **Caveat on "rendered pixel".** Rattle targets x86-64 Linux userspace only and has multi-process verification as an open question. "NIC to pixel" therefore stops at the server boundary unless the frontend is server-driven (hypermedia/morph). In that case the server can trace up to the exact DOM patch it sends, and the browser remains outside the verified trace.

### Gaps
- No dedicated sources on Pixie or Parca were retrieved. [unverified, prior knowledge]: Pixie (New Relic donated it to the CNCF) uses eBPF for protocol-level auto-tracing in Kubernetes. Parca does continuous eBPF profiling (Polar Signals).
- [unverified, prior knowledge] Dapper (Google, 2010 tech report) established sampled RPC tracing with trace and span IDs. It is the ancestor of Zipkin, Jaeger and OTel and sampled at low rates (e.g. 1/1024) to bound overhead.
- No source found for any existing system that produces "one trace from NIC to SQL row to rendered pixel". This appears to be unclaimed territory.

## Web envelope-pushing ideas, 2024 to 2026

### Takeaway
WASI 0.3 (June 2026) made async a first-class part of the WebAssembly Component Model. Ladybird shipped its first alpha in November 2026 as a fourth independent engine, with parts moving to Rust. Server-driven hypermedia (Datastar, LiveView) is gaining ground. Each is relevant as a target or interface for a verified stack: WASI components as a verified-module boundary, and server-driven UI to minimise unverified client code.

### Cited Findings
- WASI 0.3.0 was released on June 11, 2026. It rebases WASI onto the Component Model's native async primitives (`async func`, `stream<T>`, `future<T>`) built into the Canonical ABI. Per the official docs, the `wasi:io` package was removed (one third-party source claims "updated" instead; prefer the official docs). Sources: [Bytecode Alliance: WASI 0.3](https://bytecodealliance.org/articles/WASI-0.3); [wasi.dev releases](https://wasi.dev/releases); [Component Model async design](https://component-model.bytecodealliance.org/design/async.html)
- WASI 0.3.1 added a `map<K, V>` type (adopted Aug 6, 2026). Wasmtime 46 enables Component Model Async by default. jco supports all of WASI 0.3. Sources: [wasi.dev releases](https://wasi.dev/releases); [Bytecode Alliance: WASI 0.3](https://bytecodealliance.org/articles/WASI-0.3)
- The Rust project's 2026 goals include bringing a `wasm32-wasip3` target to tier 2. Sources: [Rust project goals 2026: wasm components](https://rust-lang.github.io/goals/2026/wasm-components.html)
- Ladybird released its first alpha on Nov 23, 2026, for macOS and Linux. Its engine is "built from the ground up" (HTML parsing, CSS, layout, JS, WebAssembly). A July 2026 update describes moving style and layout to Rust. An October 2026 update covered a JS JIT and a new WebAssembly engine. The roadmap has a beta in 2027 and a stable release in 2028. Sources: [Simon Willison, Nov 2026](https://simonwillison.net/2026/nov/23/ladybird); [Phoronix](https://phoronix.com/news/Ladybird-Browser-Alpha); [gHacks, Nov 2026](https://www.ghacks.net/2026/11/27/ladybird-browser-enters-alpha-bringing-a-fourth-independent-engine-to-the-web/); [ladybird.org](https://ladybird.org/)
- Datastar and SSE-based server-driven UIs are positioned as a LiveView alternative ("hypermedia over JSON", SSE instead of WebSockets). Sources: [PhoenixDatastar on Hex](https://hexdocs.pm/phoenix_datastar/readme.html); [Elixir Forum](https://elixirforum.com/t/phoenixdatastar-a-liveview-like-experience-for-phoenix-using-datastars-sse-signals-architecture/74600)

### Inferences
Envelope-pushing ideas for a Rattle stack, ranked by how much verification composability adds:
1. **A verified HTTP/1.1 + HTTP/2 + QUIC/HTTP/3 parser, framer and state machine whose spec is the RFC.** Parsers are the classic memory-safety and request-smuggling surface. A verified QUIC stack in userspace fits Rattle's userspace-only target well, since QUIC already lives in userspace in most deployments.
2. **Server-driven UI whose diff protocol is specified.** The server proves that the patch stream applied to DOM state yields the rendered view model, and the browser just applies patches.
3. **WASI 0.3 components as a capability-typed boundary.** Rattle modules compiled to components could interoperate with untrusted polyglot code at a typed async interface.
4. **Embedded DB in-process (SQLite/libSQL-style), the edge-database pattern.** This removes the network hop between app and DB, so a request trace becomes a single process's call graph. That suits Rattle while multi-process verification is open.

### Gaps
- Not researched this session. [unverified, prior knowledge] items:
  - Cloudflare D1 (SQLite at the edge) and Turso/libSQL (SQLite fork; Turso is also rewriting SQLite in Rust as "Limbo"/"Turso DB").
  - Local-first/CRDT sync engines: Automerge, Yjs, ElectricSQL, Zero/Replicache, LiveStore.
  - Servo: moved to the Linux Foundation Europe in 2023, with releases resuming 2025.
  - The Flow browser (Ekioh).
  - Boa: a Rust JS engine, high test262 conformance.
  - Nova: a data-oriented Rust JS engine.
  - React Server Components; zero-copy serialization (Cap'n Proto, FlatBuffers, rkyv).
  - Verified parsers in production browsers: Firefox uses formally verified HACL* crypto. EverParse-generated parsers are used in Windows Hyper-V and other Microsoft components (not browsers per se).
  - WebTransport status.
- No source found for Rattle itself. All Rattle-specific characteristics come from the assignment brief.

## Rough performance ceilings (requests/sec per core, p99, kernel-bypass)

### Takeaway
TechEmpower Round 23 (results announced March 17, 2025) is the latest widely cited reference. Top Fortunes entries are ~1.33M req/s for may-minihttp and ~1.23M for h2o, and a third-party blog reports ~12M plaintext responses/s for the top Go entry on R23 hardware. Per-core figures are not published directly and have to be derived from hardware core counts. Kernel-bypass designs (Seastar on DPDK) historically claimed ~1M transactions/sec per node for a full database. Unikernels add 1.7x to 2.7x over a Linux guest for nginx-class workloads.

### Cited Findings
- TechEmpower announced Round 23 on Mar 17, 2025, reporting a substantial performance increase across the board, particularly in network-bound tests, driven by new test infrastructure. Round 23 numbers are not directly comparable to Round 22. Sources: [TechEmpower blog: Round 23](https://www.techempower.com/blog/tag/round-23/); [TFB GitHub issue linking R23 results](https://github.com/TechEmpower/FrameworkBenchmarks/issues/9589)
- Round 23 Fortunes test (DB query, HTML templating): may-minihttp (Rust) 1,327,378 req/s and h2o (C) 1,226,814 req/s (92.4% of the leader). Sources: [TechEmpower benchmarks R23](https://www.techempower.com/benchmarks/); [mirror viewer](https://frameworkbenchmarks.better-web.org/)
- Plaintext R23: a third-party blog reports Go Fiber at ~11.99M responses/s on R23 hardware. This is unverified against TechEmpower raw data. Sources: [rustvsgo.com](https://rustvsgo.com/)
- Caveat on benchmark validity: analyses argue that top TechEmpower Rust entries use benchmark-specific techniques (e.g. pipelining, minimal HTTP parsing) not representative of production frameworks. Sources: [Kerkour: Lies, damned lies, and Rust in TFB](https://kerkour.com/rust-techempower-benchmarks); [Kerkour: How can Rust be so fast in TFB](https://kerkour.com/rust-fast-techempower-web-framework-benchmarks)
- Conflicting evidence on whether TechEmpower is still active:
  - One GitHub issue in an unrelated repo claims TechEmpower "sunset the project in March 2026". This is weakly sourced.
  - TechEmpower itself published a benchmark-related blog post on Mar 16, 2026.
  Sources: [nurl-lang issue #1974](https://github.com/nurl-lang/nurl/issues/1974); [TechEmpower blog, Mar 2026](https://techempower.com/blog/2026/03/16/how-our-benchmarks-led-to-a-25x-mongodb-performance-improvement/)
- Seastar/ScyllaDB (2015): ~1M transactions/sec per node, attributed partly to the DPDK userspace TCP/IP stack. Sources: [DPDK dev list, Sep 2015](https://mails.dpdk.org/archives/dev/2015-September/023869.html)
- Unikraft: 1.7x to 2.7x throughput over Linux guests for nginx, Redis and SQLite. Sources: [arXiv 2104.12721](https://arxiv.org/abs/2104.12721)

### Inferences
- [Derived, verify hardware] The R23 environment is believed to use a dual-socket many-core Xeon server with 40GbE (unverified this session). On that basis, ~12M plaintext req/s is roughly 100k to 300k req/s per core with HTTP pipelining. Fortunes at ~1.3M implies roughly 10k to 30k DB-backed req/s per core. These derivations depend on core counts not confirmed here and should be re-checked before publication.
- A kernel-bypass verified stack (verified TCP, TLS and HTTP in one shard-per-core address space) is plausibly competitive with the top of TechEmpower if it adopts Seastar's design: no cross-core sharing, a run-to-completion poll loop and zero-copy buffers. Verification mostly costs bounds checks that proofs can eliminate. The realistic pitch is "Seastar-class throughput with proofs" rather than a new ceiling. That rests on the assumption that proved-safe code can drop runtime checks, which is not benchmarked anywhere found.
- With Rattle limited to Linux userspace today, the near-term path to kernel bypass is AF_XDP or DPDK from userspace, or io_uring. All of these are userspace-compatible and need no kernel target, but they add hardware and driver trust assumptions outside the formal x86 + Linux process model.

### Gaps
- Exact R23 plaintext, JSON and composite leaders and numbers could not be retrieved: the results viewer is interactive JS and was not fetched.
- No authoritative p99 latency data for top HTTP servers was found. TechEmpower reports throughput, plus latency only in its raw data.
- No published per-core req/s figure was found for Seastar's HTTP server or for DPDK/F-Stack HTTP stacks. [unverified, prior knowledge] Research systems IX (OSDI 2014), mTCP (NSDI 2014), Shenango (NSDI 2019), Caladan (OSDI 2020) and Demikernel (SOSP 2021) report microsecond-scale tail latencies with kernel bypass. These are the right citations for a "what kernel bypass reaches" section and should be fetched.
- Whether TechEmpower is still running new rounds in late 2026 is unresolved.
