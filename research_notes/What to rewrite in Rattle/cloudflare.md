# Cloudflare engineering: rewrites, performance, security, outages and formal methods (2023 to Dec 2026)

Research date: 2026-12-19. All claims dated. "Fetched" = primary page read in this session. Items marked [unverified this session] come from secondary sources or were not re-fetched; treat with care. GitHub star counts could NOT be collected (GitHub API access was blocked in this session); see Gaps.

## Pingora and the core proxy rewrites (Pingora, FL2/Oxy, TLS termination)

### Takeaway
Cloudflare has replaced NGINX/LuaJIT in two stages: Pingora (Rust, origin-facing proxy, 2022, open-sourced Feb 2024) and FL2 (Rust, the core "brain" proxy built on the Oxy framework, started July 2024, most traffic migrated by Sept 2025, FL1 shutdown planned early 2026). Both rewrites report roughly half to a third of the CPU/memory of their predecessors, and Cloudflare explicitly credits Rust's type system with making FL2 immune to the Dec 5 2025 outage bug. The remaining NGINX layer (HTTP/TLS termination) was being rewritten in Rust as of late 2025.

### Cited Findings
**Pingora (post dated 2022-09-14, fetched)**
- Pingora serves "over 1 trillion requests a day" and uses about 70% less CPU and 67% less memory than the old NGINX-based service under the same traffic ("a third of the CPU and memory") — [Cloudflare blog, How we built Pingora](https://blog.cloudflare.com/how-we-built-pingora-the-proxy-that-connects-cloudflare-to-the-internet/)
- Connection reuse for one major customer rose from 87.1% to 99.92%; new origin connections for that customer dropped 160x; across all customers ~1/3 as many new connections/s — same source.
- Median TTFB down 5 ms, p95 down 80 ms; "434 years of handshake time" saved per day — same source.
- "A few hundred trillion requests without crashing due to its own service code"; crashes traced to kernel bugs or hardware faults — same source.
- Reasons for leaving NGINX: per-worker process model causes CPU imbalance and per-worker connection pools (poor connection reuse called "the most critical problem"); hard to add features (e.g. retry to different origin with different headers); C memory-safety risk; Lua performance; inactive NGINX community — same source.

**Pingora open source and River**
- Pingora open-sourced Feb 2024 under Apache 2.0 as a library/toolset, not a binary; Cloudflare announced collaboration with ISRG's Prossimo project — [Cloudflare blog, Open sourcing Pingora](https://blog.cloudflare.com/pingora-open-source)
- River: Prossimo's memory-safe reverse proxy built on Pingora, announced Feb 2024; latest release v0.5.0 (2024-08-30); project page says development "currently paused" [status date unclear] — [memorysafety.org River announcement](https://www.memorysafety.org/blog/introducing-river/); [River initiative page](https://www.memorysafety.org/initiative/reverse-proxy)
- Thoughtworks Tech Radar lists Pingora and notes newer proxies such as River build on it — [Thoughtworks Radar](https://www.thoughtworks.com/en-us/radar/languages-and-frameworks/pingora)

**FL2 (post dated 2025-09-26, fetched)**
- FL1 = NGINX + OpenResty + LuaJIT, first commit January 2010 ("nginx-fl initial configuration"); PHP product logic removed 2013. Lua became hard to debug/extend and LuaJIT bugs cost significant engineering time — [Cloudflare blog, FL2 post (20-percent-internet-upgrade)](https://blog.cloudflare.com/20-percent-internet-upgrade/)
- FL2 project created July 2024; written in Rust on the **Oxy** framework (which also powers Zero Trust Gateway and iCloud Private Relay); >100 engineers, >130 modules — same source.
- Module system: modules may perform **no I/O**, phases run in a fixed order, inputs/outputs declared and **checked at compile time**; filters decide which modules run — same source. (Relevant to Rattle: this is already a "pure function over request state" architecture.)
- Restart machinery: systemd socket activation; Cloudflare built **shellflip** to replace Go's tableflip for graceful restarts — same source.
- Performance: median response time improved 10 ms (25%) per third-party CDNPerf; FL2 uses "less than half the CPU of FL1" and much less than half the memory — same source.
- Testing: internal **Flamingo** system fires thousands of concurrent end-to-end requests at FL1 and FL2 to diff behaviour (differential testing); staged rollout with automatic pause/rollback; requests FL2 can't handle fall back to FL1; features ship in 48 hours vs weeks under FL1 — same source.
- Main cause of novel FL2 crashes so far: hardware failure — same source.
- Rollout: free customers first in early 2025, "most of our customers" on FL2 by 2025-09-26; FL1 turn-off planned early 2026; the HTTP/TLS termination layer (still NGINX) being rewritten in Rust, expected early 2026 — same source.

### Inferences
- The FL2 module contract (no I/O, fixed phases, declared inputs/outputs) is a near-ideal target for functional-correctness specs: each module is a total function over request state. A verified "Rattle FL2-style module host" is a credible, attention-grabbing demo.
- The last NGINX layer (TLS/HTTP termination) is the highest-attack-surface piece and was still being rewritten as of late 2025; a verified HTTP/1.1+TLS-termination front end directly mirrors Cloudflare's own priority.
- Cloudflare's assurance strategy is differential testing (Flamingo) plus staged rollout, not proof; proofs would be complementary.

### Gaps
- Whether FL1 was actually turned off in 2026 and whether the Rust TLS-termination rewrite shipped: not confirmed in sources read (the May 2026 Code Orange post does not mention it).
- Current GitHub stars for cloudflare/pingora and adoption numbers: not collected (GitHub API blocked).
- Whether Oxy is open source: not established (I believe it is internal; Cloudflare published "foundations" library separately, unverified this session).

## Workers runtime, storage and compute platform (workerd, Durable Objects, D1, R2, Containers)

### Takeaway
Through 2025-2026 Cloudflare steered its developer platform toward stateful AI agents: SQLite-backed Durable Objects went GA (2025), Durable Object "Facets" give each Dynamic Worker its own SQLite DB (April 2026), Sandboxes went GA, and in Dec 2026 open-source workerd gained experimental multi-machine clustering for Durable Objects. Primary-source coverage for Containers GA is thin.

### Cited Findings
- SQLite in Durable Objects GA with 10 GB SQLite DB per object (changelog dated 2025-04-07; community post dates GA July 2025 after Sept 2024 beta — dates conflict) — [Cloudflare changelog](https://developers.cloudflare.com/changelog/post/2025-04-07-sqlite-in-durable-objects-ga/); [Cloudflare Community](https://community.cloudflare.com/t/durable-objects-workers-sqlite-in-durable-objects-ga-with-10gb-storage-per-object/819616)
- SQLite-backed DOs available on Workers Free plan; storage billing targeted Jan 2026 — [DO release notes](https://developers.cloudflare.com/durable-objects/release-notes/)
- Durable Object Facets (April 2026): Dynamic Workers can instantiate DOs with their own isolated SQLite DBs, "give each AI-generated app its own database" — [Cloudflare blog](https://blog.cloudflare.com/durable-object-facets-dynamic-workers/)
- Sandboxes GA, DO Facets and unified CLI listed as Agents Week 2026 items [secondary] — [lilting.ch](https://lilting.ch/en/articles/cloudflare-agents-week-sandboxes-facets-unified-cli)
- D1 read replication public beta via Sessions API — [Storage changelog](https://developers.cloudflare.com/changelog/product-group/storage/5/)
- Containers GA April 2026 [unverified, single third-party source] — [jwatte.com](https://jwatte.com/blog/cloudflare-developer-platform/)
- workerd experimental multi-machine clustering so Durable Objects run across your own machines; KV, Queues, D1, R2, Workflows, static assets experimental; dated ~2026-12-03 [secondary] — [Sulat news](https://news.sulat.com/2026/12/05/workerd-durable-objects/); [ubitools](https://www.ubitools.com/cloudflare-self-hosted-durable-objects/)
- Workers runtime now split into independent deployment segments by customer cohort (free first); Workers deployment triggered >50 times in one 7-day period (post dated 2026-05-01) — [Code Orange: Fail Small complete](https://blog.cloudflare.com/code-orange-fail-small-complete/)

### Inferences
- The isolation boundary in Workers is V8 isolates (C++ JIT with a long CVE history). A verified sandbox/runtime for untrusted tenant code (e.g. a verified Wasm runtime or verified isolate host) would speak directly to the "Dynamic Workers running AI-generated code" story Cloudflare pushed in 2026.
- A verified embedded SQL storage engine (SQLite-compatible subset) per-object is a plausible Rattle target given DO/D1 centrality, but large in scope.

### Gaps
- Request volumes / customer counts for Workers, R2, D1 in 2026: not found.
- Primary confirmation of Containers GA and of the workerd clustering announcement.
- workerd GitHub stars not collected.

## Other Rust and security infrastructure (quiche, BoringSSL/rustls, Quicksilver, 1.1.1.1, wirefilter, boringtun, ECH, post-quantum)

### Takeaway
Post-quantum key agreement (hybrid ML-KEM) is on by default and covered ~73% of human traffic by Dec 2026, but origin-side support lags (~18%). I could not re-verify details on quiche, wirefilter, boringtun, Quicksilver or ECH in this session.

### Cited Findings
- 73% of human traffic to Cloudflare post-quantum encrypted, Cloudflare update dated ~2026-12-01 [secondary aggregators] — [qubitwire](https://qubitwire.com/articles/cloudflare-73-percent-post-quantum-traffic-origin-gap); [hadamard tracker](https://hadamard.com/post-quantum-tracker/cloudflare/)
- Timeline [secondary]: majority of human traffic PQ by last week of Oct 2025; >65% on 2026-04-07; ~70% of browser traffic on 2026-09-29; 71.2% of human requests vs 18.3% of origins supporting PQ in Oct 2026 per Cloudflare Radar — [technologychecker.io](https://technologychecker.io/blog/post-quantum-encryption-statistics); [allsecurex tracker](https://allsecurex.com/blog/pqc-adoption-tracker-2026.html)
- PQ authentication (certificates) not deployed on the public web as of these sources — [airesearchcenter](https://airesearchcenter.org/insights/post-quantum-default-new-pki)
- 1.1.1.1 incidents: July 14 2025 global outage; Jan 8 2026 "What came first: the CNAME or the A record?" (record-ordering resolution failures); Oct 4 2023 lookup failures; June 27 2024 BGP hijack/route leak — [postmortem.io index](https://postmortem.io/companies/cloudflare/)

### Inferences
- Verified TLS 1.3 + hybrid ML-KEM handshake, and a verified QUIC/HTTP/3 stack (quiche equivalent), are high-value Rattle targets: parsers + state machines + crypto glue, where C/Rust today rely on fuzzing.
- The Jan 2026 CNAME/A ordering bug in 1.1.1.1 is a classic spec-conformance bug (RFC semantics vs implementation) that a functional-correctness spec of a DNS resolver would target.

### Gaps
- quiche, boringtun, wirefilter details and current stats, Quicksilver rewrite status, ECH rollout percentage, rustls vs BoringSSL usage: not researched successfully in the call budget. Known repos: github.com/cloudflare/quiche, cloudflare/boringtun, cloudflare/wirefilter [unverified this session].

## Major outages and incidents 2017-2026, and what verification could have prevented

### Takeaway
Cloudflare's worst recent outages are dominated by (a) unvalidated internally generated config propagating globally in seconds and (b) code assuming valid input (Rust `.unwrap()` Nov 2025; Lua nil index Dec 2025; empty API filter treated as "all" Feb 2026). Type systems already caught one (FL2 immune to Dec 5 2025); proofs of totality/absence of panics plus input-validation specs would plausibly have caught the code-level halves of Nov 2025, Dec 2025, Feb 2026, 2019 and Cloudbleed. The rollout/process halves (global config push, no gradual deploy) are not code-verification problems.

### Cited Findings
**Nov 18 2025 global outage (fetched)**
- Root cause: a ClickHouse permissions change (11:05 UTC) made the Bot Management feature-file query (no database filter) return duplicate rows from the `r0` schema; file size roughly doubled — [Cloudflare blog, 18 Nov 2025 outage](https://blog.cloudflare.com/18-november-2025-outage/)
- FL2 preallocates for a feature limit "Currently ... set to 200" (vs ~60 used); exceeding it returned Err and code called `unwrap()`, panicking: "called Result::unwrap() on an Err value", crashing `fl2_worker_thread` and returning HTTP 5xx — same source.
- FL1 customers got no 5xx but all traffic got bot score 0 (false positives for blocking rules) — same source.
- Timeline: impact 11:28 (post also says 11:20), main impact resolved 14:30, all services 17:06 UTC; "the majority of core traffic" stopped; file regenerated every 5 min, flapping depending on which ClickHouse nodes were updated — same source.
- Remediations: treat Cloudflare-generated config like user input; more global kill switches; stop core dumps overwhelming resources; review failure modes across all proxy modules — same source.

**Dec 5 2025 outage (fetched)**
- ~25 min (08:47 to 09:12 UTC), ~28% of all HTTP traffic; only FL1 customers with the Managed Ruleset — [Cloudflare blog, 5 Dec 2025 outage](https://blog.cloudflare.com/5-december-2025-outage/)
- Trigger: raising WAF body buffer from 128 KB to 1 MB (Next.js default) to protect against React Server Components CVE-2025-55182; a second change disabling an internal WAF test tool went through the global config system (fleet-wide in seconds) — same source.
- Bug: killswitch skipped an "execute" rule; Lua then did `rule_result.execute.results = ...` → `attempt to index field 'execute' (a nil value)`; bug undetected "for many years" — same source.
- FL2 (Rust) not affected: "this type of error is prevented by languages with strong type systems" — same source.

**Feb 20 2026 BYOIP outage (fetched)**
- Cleanup sub-task called `/v1/prefixes?pending_delete` with no value; server treated empty value as "all", queued every BYOIP prefix for deletion; ~1,100 of 4,306 BYOIP prefixes (~25%) withdrawn via BGP; impact 17:56 to 23:03 UTC (6h7m); bug merged Feb 5 — [Cloudflare blog, Feb 20 2026 outage](https://blog.cloudflare.com/cloudflare-outage-february-20-2026/)
- `pending_delete` flag handled as a string, making validation hard; fixes: standardize API schema, separate operational vs configured state with snapshot rollback, circuit breaker on mass withdrawals; change was itself part of Code Orange and preventive measures were not yet deployed — same source.

**Code Orange: Fail Small (announced Dec 2025, completed; post dated 2026-05-01, fetched)**
- **Snapstone**: bundles config changes into packages for gradual, health-mediated rollout with automatic rollback; "fail stale" to last-known-good config, else explicit fail-open/closed per case — [Code Orange complete](https://blog.cloudflare.com/code-orange-fail-small-complete/)
- Mandatory **Engineering Codex** enforced via AI code review; rule: no `.unwrap()` outside tests and `build.rs`; services must validate upstream dependencies are in expected state — same source.
- Break-glass paths for 18 key services; drill on 2026-04-07 with >200 engineers — same source.
- Plan announcement — [Cloudflare blog, Fail Small resilience plan](https://blog.cloudflare.com/fail-small-resilience-plan/)

**Other incidents (index, root causes not individually fetched)**
- 2026: Jan 8 (1.1.1.1 CNAME ordering), Jan 22 (Miami IPv6 route leak), Feb 20 (BYOIP), May 5 (.de TLD DNSSEC), Aug 27 "Cross-request KV cache exposure in the GLM-5.3 Workers AI model ... remediation with SGLang" (data exposure) [title only, unverified detail]. 2025: Feb 6 & Mar 21 R2, Jun 12 Workers KV (third-party dependency), Jul 14 1.1.1.1, Aug 21 AWS us-east-1 congestion, Sep 12 dashboard/API. 2024: Jun 20 rate-limit infinite loop, Nov 14 lost Logpush logs. 2023: Jan 24 service tokens, Oct 30 KV, Nov 2 control plane (PDX data center), Nov 23 Thanksgiving breach (Okta-derived credentials) — [postmortem.io Cloudflare index](https://postmortem.io/companies/cloudflare/)
- July 2 2019: a WAF managed-rule regex with catastrophic backtracking exhausted CPU globally (~27 min); Cloudflare then moved toward non-backtracking regex engines [from training knowledge, not re-fetched] — [Cloudflare blog, Details of the July 2 2019 outage](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)
- Cloudbleed, Feb 2017: Ragel-generated HTML parser in C buffer overrun (end-of-buffer check using `==` rather than `>=`) leaked uninitialized memory into responses [from training knowledge, not re-fetched] — [Cloudflare blog, Incident report on memory leak caused by Cloudflare parser bug](https://blog.cloudflare.com/incident-report-on-memory-leak-caused-by-cloudflare-parser-bug/)

### Inferences (which verification would have prevented)
- **Cloudbleed (2017)**: memory-safety proof → prevented outright (out-of-bounds read impossible). Strongest "proof would have stopped it" example.
- **2019 regex**: a proof of bounded running time / linear-time matching (or a verified RE2-style engine) → prevented CPU exhaustion. Termination/complexity bounds are a Rattle-relevant property.
- **Nov 2025 unwrap**: a "no panics" / totality proof forces handling the Err path; the 200-feature limit becomes a stated precondition the caller must discharge (with the input coming from an external file, the verifier forces a runtime check + fallback). Would have prevented the crash, not the bad file. Note FL1 still produced wrong output (bot score 0), so a functional-correctness spec matters, not only crash-freedom.
- **Dec 2025 Lua nil**: Rust's type system already prevented it in FL2; any verified language trivially does.
- **Feb 2026 empty filter = all**: a typed/verified API schema (option type for filter, spec "deletes only prefixes marked pending") prevents it; this is a spec bug, so verification helps only if the spec is right.
- **Common thread**: Cloudflare's own remediation is "treat generated config as untrusted input" and "validate upstream state" — exactly properties a verified config loader/parser with proven fallback ("fail stale") semantics can guarantee. A verified config-ingestion and staged-rollout component is a strong, on-message Rattle demo.
- Rollout process failures (global propagation in seconds) are outside code verification; TLA+-style protocol verification of the rollout system could address it, but Rattle's code-level proofs would not.

### Gaps
- Root causes of the 2026 Jan 8, Jan 22, May 5 and Aug 27 incidents not read; the Aug 27 Workers AI KV-cache cross-request exposure looks like an isolation bug worth reading for the report.
- No source gives % of global traffic affected on Nov 18 2025.

## Formal methods, fuzzing and simulation at Cloudflare

### Takeaway
The only Cloudflare primary source found on formal verification is Topaz: a custom model checker (Racket + Rosette) that verifies authoritative-DNS policy programs on every change. No evidence found of TLA+, Kani, or deterministic simulation testing at Cloudflare; their dominant assurance tools are differential testing (Flamingo), staged health-mediated rollout (Snapstone), and AI-enforced coding rules.

### Cited Findings
- Topaz: Cloudflare formally verifies programs (custom Lisp-like policy language) executed by its authoritative nameserver per DNS query, to prevent conflicting configs; checker written in Racket + Rosette, runs on every change before deploy; cost: the Racket model interpreter must be kept in lockstep with the Go production interpreter — [Cloudflare blog, Topaz policy engine design](https://blog.cloudflare.com/topaz-policy-engine-design/)
- Flamingo differential testing FL1 vs FL2 — [Cloudflare blog FL2](https://blog.cloudflare.com/20-percent-internet-upgrade/)
- Code Orange post mentions drills, health monitoring and AI code review but no formal methods, fuzzing or simulation — [Code Orange complete](https://blog.cloudflare.com/code-orange-fail-small-complete/)
- Searches for Cloudflare + TLA+/Kani/deterministic simulation returned no Cloudflare publications (search 2026-12-19) — [search note; e.g. unrelated third-party TLA+ models of "Cloudflare hook claims"](https://github.com/magoz/yolk-sdk/pull/462)

### Inferences
- The Topaz "model interpreter must track the production interpreter" cost is exactly the gap a Rattle-style approach closes: verify the production code itself down to machine code, rather than a separate model. Good framing line for the report.
- Cloudflare is a receptive audience: they already accept formal verification for a config-correctness problem (DNS policy) and publicly blame "code that assumed valid inputs" for their two biggest 2025 outages.

### Gaps
- Fuzzing practice (OSS-Fuzz for quiche etc.) not verified this session.

## AI agents, MCP and edge infrastructure for AI (2025-2026)

### Takeaway
Cloudflare positioned itself as the infrastructure layer for agents: Agents SDK on Durable Objects, remote MCP hosting, a 2026 Agents Week, support for the stateless MCP 2026-07-28 spec (Agents SDK v0.20.0), Project Think, and Dynamic Workers / DO Facets for running AI-generated apps with isolated databases.

### Cited Findings
- "The next generation of MCP" (Aug 2026): new MCP version has a rewritten stateless core so MCP servers run as a single Worker without stateful infrastructure — [Cloudflare blog, MCP v2](https://blog.cloudflare.com/mcp-v2)
- Agents SDK v0.20.0 (changelog 2026-07-27) adds client/server support for MCP spec 2026-07-28 release candidate; Workers serve tools/prompts/resources/elicitation without transport session or Durable Object — [Cloudflare changelog](https://developers.cloudflare.com/changelog/post/2026-07-27-agents-sdk-v0.20.0-mcp-sdk-v2/)
- Draft deprecates Roots, Sampling, Logging, HTTP+SSE transport and Dynamic Client Registration [community mirror] — [Cloudflare Community](https://community.cloudflare.com/t/agents-workers-agents-sdk-adds-mcp-specification-2026-07-28-support/943386)
- Project Think: preview of the next Agents SDK generation — [Cloudflare blog, Project Think](https://blog.cloudflare.com/project-think/)
- Agents Week tag page — [cloudflare.com/agents-week/updates](https://www.cloudflare.com/agents-week/updates/). Dates conflict across secondary sources: one dates Agents Week items to April 13 2026 ([lilting.ch](https://lilting.ch/en/articles/cloudflare-agents-week-sandboxes-facets-unified-cli)), another describes an "August 2026" Agents Week with 27 announcements ([agnt.one](https://agnt.one/blog/cloudflare-agents-week-august-2026)); there may have been two agent-focused weeks.
- WriteGuard (fine-grained controls for MCP server portals) private beta; WebMCP developer preview [secondary summary of Cloudflare posts] — search result summary, see [xergioalex recap](https://xergioalex.com/blog/cloudflare-agents-week-2026/)
- Aug 27 2026 Workers AI incident: cross-request KV cache exposure in GLM-5.3 model served via SGLang [title only] — [postmortem.io](https://postmortem.io/incidents/cloudflare--2026-08-27--workers-ai-glm-5-3-cross-request-kv-cache-exposure/)

### Inferences
- An agent-facing verified component (e.g. a verified MCP/JSON-RPC server core, or a verified sandbox for agent-generated code) would ride Cloudflare's 2026 narrative.
- The Workers AI cross-request KV-cache leak is an inference-serving isolation bug: a verified tenant-isolation property for an inference cache/scheduler is a timely and attention-grabbing target (though GPU-side code is outside Rattle's x86-64-only scope; the host-side scheduler/cache indexer is not).

### Gaps
- Agents SDK GitHub stars, MCP server counts hosted on Cloudflare: not collected.

## End-to-end request tracing at Cloudflare

### Takeaway
Customer-facing: "Cloudflare Traces" (open beta, ~Oct 2025) emits each request's path through Cloudflare (security rules, transforms, cache, routing, Workers, origin) as OpenTelemetry spans over OTLP, propagates W3C traceparent, and is searchable by Ray ID. Internal: the Ray ID (`cf-ray` header) is the cross-system join key.

### Cited Findings
- Cloudflare Traces: traces extend beyond Workers to the whole request path; OTLP export; accepts/forwards W3C traceparent; Trace Rules for sampling; search by Ray ID in dashboard — [Cloudflare blog, Introducing Cloudflare Traces](https://blog.cloudflare.com/cloudflare-tracing)
- Workers automatic tracing open beta — [Cloudflare blog](https://blog.cloudflare.com/workers-tracing-now-in-open-beta)
- Observability platform: retention up to one year for logs/traces; more OTel APIs coming — [Cloudflare blog, One observability platform](https://blog.cloudflare.com/one-observability-platform)
- Ray ID in `cf-ray` is the main join key for logs, firewall events and traces [third-party guide] — [davidtofan.com](https://davidtofan.com/articles/cloudflare-observability-where-to-find-what/)
- Critique: data flows through Cloudflare's own ingestion/storage rather than the customer backend (contested by Cloudflare's own post saying spans can go to any OTel backend) — [thedailybrief](https://www.thedailybrief.io/article/cmv2ejwj20005l8024ny9eaut)

### Inferences
- Tracing is span/sampling-based; a verified proxy could additionally emit proof-carrying or spec-linked trace events (e.g. which verified module/phase handled the request), a differentiator but not something Cloudflare has asked for.

### Gaps
- Internal (non-customer) tracing architecture for Cloudflare's own engineers not found.
- Whether Traces left beta by Dec 2026 not checked.
- GitHub star counts for cloudflare/pingora, workerd, quiche, boringtun, wirefilter, agents, memorysafety/river: could not be retrieved (GitHub API access blocked in this session); the report writer should not cite star numbers from these notes.
