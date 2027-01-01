---
name: codebase-architecture
description: Designs repository structure and module interfaces, and deepens shallow modules where change has become expensive. Use when asked to "design the architecture", "simplify our modules", "find shallow modules", or "where should this code live". For guardrails, CI checks and unattended agent jobs use agent-ready-repo.
---

# Codebase Architecture

Decide a TypeScript codebase's structure and improve it where change has become expensive. The target is a codebase a reader can hold in their head: few surfaces, one canonical way to do each job, and behaviour where you would first look for it.

- **IS:** folder structures, module interfaces, request context and middleware pipelines, frontend/backend boundaries; architecture briefs; domain language and decision records; domain-informed deepening.
- **IS NOT:** scaffolding a new repo (`scaffold-nextjs` for a Next.js turborepo, `scaffold-cli` for a TypeScript CLI), multi-tenant domain/isolation/routing (`multi-tenant-architecture`), the content of AGENTS.md itself (`agents-md`), a plan for one feature (`planning`), a diff-scoped cleanup pass (`tidy`), structural review of a local diff (`tidy`), a product's own verify CLI, doctor command, and feature map (`app-verification`, call it by name), or the checks, markers and docs that make a structure hold (`agent-ready-repo`).

## Contents

- Modes
- References
- Design mode (new codebase)
- Deepen mode (existing codebase)
- Validation loop
- Gotchas
- Related skills

## Modes

Pick by the problem, not by the artifact, and say which you picked.

| Mode | You are here when | Output |
|------|-------------------|--------|
| **Design** | Starting a new app, service, or surface, and the structure is not decided yet | An architecture brief |
| **Deepen** | The code works, but change is expensive: concepts scattered, seams leaking, one idea under three names | Ranked opportunities, then one migrated slice |

**Design and Deepen both end at enforcement**, because a contract with no check is a suggestion. Name the check here, then run `agent-ready-repo` Harden mode to wire it in the same task when the request covers it ("and make sure it stays that way").

**"Agents keep using the old pattern" can be either skill.** If the cause is one concept living in two places, Deepen deletes the duplicate; a guardrail only freezes it. If the old thing has to stay, go straight to `agent-ready-repo`.

**When you cannot write to the repo** (no checkout, read-only request, or a question rather than a change), each mode's output degrades to its plan: the brief or the ranked opportunities, with the named checks marked unproven.

**As simple as possible, no simpler.** Every mode cuts: surfaces in Design, concepts in Deepen. The floor does not get cut: validation at trust boundaries, error handling that prevents data loss, security, accessibility, observability on anything deployed, and whatever was explicitly asked for. A simplification that reaches one of those is a bug. Where a corner is cut on purpose, mark it with its ceiling and upgrade path rather than leaving the next reader to guess whether it is finished.

Copy this to track progress, and delete the lines for modes you are not running:

```text
Codebase architecture progress:
- [ ] Mode chosen and stated (Design / Deepen)
- [ ] Design: assumptions stated, repo shape, every contract names its check, brief written
- [ ] Deepen: git hot spots, glossary, ranked opportunities with paths, one slice migrated
- [ ] Contracts that need a check handed to `agent-ready-repo` Harden mode
- [ ] Validation loop run for the modes used; evidence recorded, N/A items named
```

## References

Load only when the condition applies.

| Reference | Mode | Read when |
|-----------|------|-----------|
| [references/vocabulary.md](references/vocabulary.md) | All | Before naming a module, interface, seam, or adapter in any output; it defines the deletion test |
| [references/design-mode.md](references/design-mode.md) | Design | Running Design: the steps and the brief template |
| [references/stack-defaults.md](references/stack-defaults.md) | Design | Choosing libraries, tooling, or deploy targets |
| [references/api-design.md](references/api-design.md) | Design, Deepen | Designing endpoints, module interfaces, request context, error shapes, or forwarded credentials |
| [references/distributed-correctness.md](references/distributed-correctness.md) | Design, Deepen | The work provably touches an external system, webhook, retry, audit trail, or money. In Deepen you can grep for it; in Design it is a question about requirements, so confirm before loading rather than inferring it from the product's domain |
| [references/brief-conventions.md](references/brief-conventions.md) | Design | Writing the conventions, testing, quality-bar, or rollout and rollback sections of the brief |
| [references/deepening-existing.md](references/deepening-existing.md) | Deepen | Running Deepen: the steps, opportunity patterns, design it twice, ranking, measuring an agent-facing change, output template |
| [references/domain-language.md](references/domain-language.md) | Deepen | Writing or fixing a glossary, resolving naming divergence, recording a decision |

## Design mode (new codebase)

Load [references/design-mode.md](references/design-mode.md) for the seven steps and the brief template. The shape: question whether each surface needs to exist, state constraints and assumptions, choose the repo shape, define backend module interfaces and request context, set frontend boundaries, plan testing and release in reversible slices, and name the check behind every contract before handing the contracts to `agent-ready-repo`. Size the brief to the decisions it carries, not to the template.

## Deepen mode (existing codebase)

Goal: domain-informed deepening, not a rewrite. Load [references/deepening-existing.md](references/deepening-existing.md) for the six steps, opportunity patterns, and output template. The shape: map the domain language and decisions, scope the scan by where git history shows change lands, find opportunities with file paths and check deletion first on each, rank by leverage, migrate one vertical slice, and enforce the new seam through `agent-ready-repo` Harden mode. Design the interface twice for the top candidate only.

## Validation loop

Run the items matching the modes you ran, and record results in the output. Each needs evidence; "looks consistent" is not a pass. An item that cannot execute yet, because nothing is installed or the repo is not writable, is recorded N/A with that reason. Silently passing it is how an unenforced contract ships looking verified.

1. **Consistency** (Design, Deepen): naming, module interfaces, and middleware rules read the same across every service. Evidence: a contradiction scan with zero findings.
2. **Enforceability** (all): every contract names its lint rule, type check, or test. Evidence: an enforcement note per contract, and for any check actually installed, the pass, then fail on a deliberate violation, then pass after revert.
3. **Operability** (Design): per deployable surface, health checks, a rollback path, and observability that shows slow or stuck (p95/p99 latency per route; queue depth and oldest-job age per job type). Slow, retryable, or third-party work runs as a durable job whose state is a row in the app's existing database, not a new queue or store; call modules directly and use an event only when the caller must neither wait for nor know the consumer ([references/distributed-correctness.md](references/distributed-correctness.md)). Every automated job has a killswitch that needs no deploy; every feature states whether it fails open or closed when a dependency is down. Evidence: the rollout section names each; an event or queue between modules names why a direct call would not do.
4. **Quality gates** (whenever code changed): the repo's lint, type-check, and targeted tests (`bun run lint`, `bun run check-types`, `bun run --filter <pkg> test` or equivalents). Evidence: passing output, quoted.
5. **Net simplicity** (all): the result leaves a reader less to hold, not more. Evidence: the net change in files, surfaces, and exported names, with every increase named and paid for by what it removed elsewhere; plus, for each layer, port, or indirection introduced, the second caller or implementation that made it real. An architecture pass that only adds has failed this check even when every other item passes.

On failure: fix the brief, the conventions, or the wiring, then re-run the loop.

## Gotchas

- Microservices for a team under 5 buy a deploy pipeline, contract versioning, and an on-call surface per service. Start with a modular monorepo; split when a boundary is proven by team or scale pressure.
- App-level deps in a monorepo's root `package.json` hoist silently, so an app builds locally and breaks when deployed alone. Each app owns its deps.
- A `handler`/`service`/`dao` contract with no import-boundary rule decays at the first deadline. Add the rule (`dao` may not import `handler`) the day you write the contract.
- `"use client"` at page or layout level converts the whole subtree to client rendering and forfeits streaming and direct server data access. Push it to leaves.
- Extracting to `packages/` before 3+ apps need the code couples release cycles for nothing. The exception is the contract two surfaces already share (generated types, the RPC schema, branded IDs): that is the interface between them, and it belongs in a package at two apps.
- Dual-writing to a database and a queue or webhook without an outbox (or CDC) loses or fabricates a notification whenever one side commits and the other fails. See `references/distributed-correctness.md`.
- An externally-forceable invariant enforced by construction (unsigned type, hard CHECK) crashes or clamps when the outside world forces the state. Represent it, detect it post-factum, recover explicitly.
- Relying on `proxy.ts` as the only authorization layer: a matcher-excluded path skips it, and Server Functions post to their page's route, so a matcher change silently removes coverage. Check authorization in the handler or Server Function itself.
- A whole-codebase deepening scan without `git log` hot-spot scoping fills the list with modules nobody touches, and every entry on it is speculative by definition.

## Related skills

- `agents-md`: the AGENTS.md / CLAUDE.md file itself. This skill decides the structure that file describes.
- `agent-ready-repo`: the lint rules, CI gates, legacy markers, recipes and agent jobs that keep a decided structure from decaying. Design and Deepen both end by handing it their contracts.
- `tidy`: review and diff-scoped cleanup.
- `planning`: a plan for one feature; architecture briefs from Design mode feed into it.
- `scaffold-nextjs`, `scaffold-cli`: creating the repo this skill then structures.
- `multi-tenant-architecture`: tenant identification, isolation, and routing; this skill supplies the module layout underneath.
- `dx-audit`: the developer-facing surface a package ships outward; `api-design.md` here covers only the contract shape.
- `app-verification`: builds and maintains the verify CLI, doctor command, and feature map a repo runs itself with. Call it by name.

Maintenance only: `evals/evals.json` and `evals/evaluation-scenarios.md` hold regression scenarios for changes to this skill; neither loads during a user task.
