---
name: agent-ready-repo
description: >-
  Builds, audits and hardens a repo's guardrails and verification for coding agents: lint and CI gates, legacy markers, wayfinding docs, edit hooks and unattended agent jobs. Use when asked to "make this repo agent-friendly", "harden the repo", "agents keep making the same mistake", "which review comments keep coming back?", "which lint rules are dead?", "gate an unattended agent fix job" or "triage alerts with an agent". For a public website or docs site use agent-ready-site.
---

# Agent ready repo

The one catalogue of what makes a codebase safe for agents to work in unattended, and the order to build it in. Each item states the rule in a line, the section says why it matters, `references/audit-checklist.md` says how to check it, `references/build-playbook.md` says how to install it, and the owner named at the end of each section holds the detail: a reference here for guardrails, a sibling skill for the rest. When an owner and this file disagree, the owner wins.

The build order comes from a production monorepo of dozens of apps written mostly by agents; each step there exists because an agent-written pull request hit the failure it prevents.

- **IS:** installing the guardrails, instructions and verification in order (Build), explaining which rule applies and why (Explain), scoring a repo across every section with evidence (Audit), fixing the highest-leverage gap (Apply), wiring the check, marker, recipe or agent job a named failure needs (Harden), and mining review and bug history for missing guards (Learn).
- **IS NOT:** module and interface design (`codebase-architecture`), the content of AGENTS.md (`agents-md`), a product's verify CLI and feature map (`app-verification`), or CI speed (`ci-speedup`).
- **IS NOT:** making a public website or docs site agent-ready: llms.txt, markdown negotiation, Agent Score, AFDocs, agent 404s (`agent-ready-site`).

## Files

| File | Read when |
|------|-----------|
| `references/monorepo.md` | Any mode with multiple workspaces, or when asked what an ideal agent-friendly monorepo looks like. Trace one change through its consumers. Skip for a single project. |
| `references/build-playbook.md` | Build mode, or Apply mode when the gap is a missing step: the ordered steps, each with the incident behind it, its check and its owner |
| `references/audit-checklist.md` | Audit mode: rule, check and owner per row, and the verdict rules |
| `references/doctrine.md` | Explain mode: worked examples of each rule in a real repo |
| `references/diagnostics.md` | Writing a lint, type, build, startup or guard message that names the fix |
| `references/recurring-mistakes.md` | Learn mode: collecting and grouping past mistakes, counting a spreading pattern, testing whether a rule can go |
| `references/enforcement-ladder.md` | Adding any check to a repo that already violates it: rungs, rollout, proof |
| `references/guardrail-tooling.md` | Choosing and wiring checks: dead code, duplication, cycles, boundaries, file size, staleness gates |
| `references/contagion-markers.md` | The repo has legacy, generated, dual-path or deliberately simplified code |
| `references/wayfinding.md` | Agents cannot find things, or keep re-deriving the same path |
| `references/verification-tiers.md` | Defining which commands an agent runs, and when |
| `references/agent-runtime.md` | The post-edit hook, the permission allowlist, or a job where an agent drafts fixes or triages alerts unattended |
| `references/laws.md` | Adding or reviewing a law or a repo-level promise: fast-check, census with a planted mutant, TLA+, Lean, and their limits |

## Modes

- **Build:** walk `references/build-playbook.md` in order, skipping steps the repo already passes (check each with its audit row first). Each step lands green with its existing violations fixed or listed, and is proven to bite. Done when the repo's one `check` command exits 0, a planted violation of every guard added fails with a message naming the fix, and the plants are reverted.
- **Explain:** find the section, state the rule, why it applies to this code, the check that would prove it, and the owner to read next. Done when all four are in the answer.
- **Audit:** score every section with `references/audit-checklist.md`. Give a verdict per section and evidence per row. List each gap with the row's check as its done condition. File tasks only when authorised.
- **Apply:** pick the highest-leverage gap: first anything blocking verification, then the highest ladder rung that stops a recurring mistake, then the rest. Fix it by its owner's method and the hardening steps below, prove it (a planted violation fails, the check passes), and delete any prose the fix replaces. Done when the row's check passes in the working tree.
- **Harden:** the failure is already named ("agents keep extending the old store", "CI runs knip but dead code still merges", "triage alerts with an agent"). Run the hardening steps below on that failure only. Done when each check passes, fails on a planted violation and passes again after the revert.
- **Learn:** follow `references/recurring-mistakes.md` to find out what this repo keeps getting wrong, not one known mistake (that is Harden). Done when every cause kept has linked PRs, the guard that missed it or none, and a proposed guard with its done condition.

## Hardening steps

Harden and Apply share these. Steps 1 to 3 always run; 4 to 6 run only when their condition holds. A request to add one check stops at step 3, because running all six loads most of the bundle for nothing.

Reach for the strongest mechanism first: structure, then lint and CI, then prose, then human review.

1. **Survey what exists:** package scripts, CI steps, hooks, lint config, the instruction file, the docs index. Note checks that run locally but do not gate the merge, checks that run in CI but cannot fail (`references/verification-tiers.md`, "Commands that lie"), and config nobody invokes. Fix the ones behind this failure; report the rest.
2. **Choose checks by the failure they prevent,** never by tool popularity (`references/guardrail-tooling.md`). Pick the two or three failures this repo actually shows.
3. **Install each check:** pick a rung for the violations that already exist (`references/enforcement-ladder.md`), ship it green, then prove it bites: run it, break it on purpose, watch it fail with a message naming the fix, revert. Wire it into the hook and CI through the same command.
4. **Wayfinding,** when agents cannot find the right thing (`references/wayfinding.md`): locality, one add-a-new-X recipe, a trust-labeled docs index whose paths all resolve.
5. **Markers,** when something must not be copied or edited (`references/contagion-markers.md`): a greppable marker at the code site naming what to use instead. If one concept simply lives in two places, `codebase-architecture` Deepen mode deletes the duplicate; a marker only freezes it.
6. **Runtime,** for hooks, allowlists and unattended jobs (`references/agent-runtime.md`).

## The catalogue

### 1. Codebase shape
The codebase is the agent's memory: it copies what it sees, so one workaround becomes the pattern.
- A few nouns (app, package, feature, route), each with one place in the tree, one name used everywhere (folder, package, deploy target), and one generator that creates it.
- Files, not registries; where a registry exists, a check fails when it disagrees with the folders.
- One writer per durable value; boundaries enforced on the import graph.
- One paved path per task; design for the least-context contributor.
- No history or reviewer comments. Legacy code is marked and fenced so it is not copied.
Owner: `references/wayfinding.md`, `references/contagion-markers.md`, `references/guardrail-tooling.md`.

### 2. Enforcement ladder
Prose rules get forgotten; only checks that fail scale to thousands of agent PRs.
- Laws, then codebase, then static analysis, then rules, skills and review, then a style guide. Take the highest rung that holds.
- Every review comment repeated twice is a missing rule.
- Guards ordered by when they fire: edit hook, pre-push, CI, nightly. One `check` command runs them all.
- Diagnostics name the fix and the owner.
- Exception lists only shrink, fail on stale entries, and carry a reason per entry.
Owners: `references/enforcement-ladder.md`, `references/agent-runtime.md`; `references/diagnostics.md`.

### 3. Laws and repo promises
Humans can review a short list of laws where they cannot review a thousand diffs.
- `LAWS.md`: invariants in plain words, each linked to the check that backs it.
- fast-check properties by default; a census with a planted mutant for repo-wide promises; TLA+ for concurrency; Lean rarely.
- Law changes go to a person; the implementation under them can change freely.
Owner: `references/laws.md`.

### 4. Verification
Without verification the human is the verifier, and nothing runs in parallel.
- `doctor` first; `verify` proves the changed features and fails if no checks ran.
- Every app has a test or a listed reason; each instruction file says what its verify command proves and what it does not.
- Deterministic seed and test accounts; per-worktree ports and databases.
- Reproduce before fixing. Report built, merged, deployed and verified-live separately.
Owners: `app-verification`; `ui-verification`; `references/verification-tiers.md`.

### 5. Agent instructions
Instructions load every session; wrong or duplicated lines cost every task.
- One root AGENTS.md; nested files hold only what differs, under a shared heading set.
- Every command in it verified by running it; every rule names the check that enforces it.
- `REVIEW.md` aimed at over-production; a docs index with trust labels; a dated lessons log.
Owners: `agents-md`; `references/wayfinding.md`.

### 6. Skills
A skill is onboarding for an agent with zero context; a bad one routes wrongly or teaches the wrong thing.
- One `skills/` folder linked into every agent's skills path; short descriptions with quoted triggers.
- Evals with neutral workspace names and a with-and-without comparison.
Owner: `agent-skills-creator`.

### 7. Parallel agents and review
Parallel agents need isolation built into the tools, and review aimed at what checks cannot catch.
- Worktree isolation that refuses the main instance; small PRs; one owner per PR.
- One required CI check; drafts skip CI; every PR names the request it answers.
- Review blocks one-caller abstractions, duplicates, mock-asserting tests and widened exceptions.
Owners: `app-verification` `worktree-isolation.md`; `ci-speedup`; `tidy`; `test-audit`.

### 8. Stack
The stack decides how much an agent can get wrong silently.
- Strictest compiler settings, branded ids, row-level security. One package manager per toolchain, env read in one file, pinned versions with written reasons.
Owners: `codebase-architecture` `stack-defaults.md`; `references/build-playbook.md`.

### 9. Tools and CLIs agents use
Agents drive tools through output and exit codes, not screens.
- JSON output, stable exit codes, errors that name the fix, dry-run, idempotent commands.
Owners: `dx-audit`; `ax-audit`.

### 10. Sites and docs agents read
- `llms.txt`, Markdown routes, agent-readiness scores.
Owners: `agent-ready-site`; `seo`.

## Permissions

Explain, Audit and Learn are read-only: Learn proposes tasks, rule changes and removals, and files or edits nothing until asked. Run non-mutating local checks freely. Use existing tests or logs for planted failures. Build, Apply and Harden can edit the working tree and rerun checks on disposable fixtures until green. Deploys and other external writes need separate permission. Loosening a law or guard needs human review, as does removing a rule, widening an exception list or weakening CI. Adding or tightening a guard does not.

## Gotchas

- The catalogue is an index. Copying an owner's detail into it creates a second copy that drifts; link instead.
- A green audit row needs evidence from this repo at this SHA. Passing because an owner skill exists is the most common false pass.
- Build mode on an existing repo: a new guard that ships red teaches everyone it is noise. List the current offenders per file in the same change, then shrink the list.
- A guard with no planted violation is unproven. The common silent failure is a glob or path that matches nothing and passes forever.
