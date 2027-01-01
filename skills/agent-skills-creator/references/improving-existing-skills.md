# Improving Existing Skills

Audit-then-rewrite protocol for a shipped skill. Use when asked to improve, audit, rewrite, review, simplify, or rightsize one.

## Contents

- Relationship to the Creation Workflow
- Should This Skill Still Exist
- Module Lens
- Audit Dimensions
- Rewrite Procedure
- Structure Normalization Decision Table
- Large Rule-Set Scoping
- Validation

## Relationship to the Creation Workflow

Improvement replaces Steps 1-4 of the Creation Workflow with audit and rewrite phases, then reuses Steps 5-8 (validate, README, smoke-test, evaluate). Never skip validation: an unvalidated rewrite is a regression risk, not an improvement.

Copy this checklist to track progress:

```text
Skill improvement progress:
- [ ] Phase A: Read the affected workflow (SKILL.md, relevant linked files, repo AGENTS.md, README entry), capture available eval results or mark the baseline unrun, decide the skill should still exist
- [ ] Phase B: Score the eleven audit dimensions (before)
- [ ] Phase C: Rewrite in the ordered procedure
- [ ] Phase D: Validate (scripts/validate.sh + re-run the same evals + re-score)
- [ ] Phase E: Re-score dimensions (after), update README one-liner, ship
```

### Phase A: Read the affected workflow first

- Read SKILL.md fully, then the references the affected workflow loads. For a whole-skill audit, cover every linked file; for a targeted fix, follow its callers and contracts without loading unrelated modes.
- Rules-based skills: read `_sections.md`, `_template.md`, and 2+ sample rules per category.
- Read the repo AGENTS.md and the skill's README entry; source of truth for install commands and conventions.
- `ls -R` the folder; `validate.sh` reports orphan files, so run it here to seed the audit.
- Capture a behavioral baseline when a runner and target model are available. Otherwise record that limitation and author concrete scenarios before broad rewrites. Scenarios are specifications, not executed evidence.

Do not edit during Phase A; mid-edit findings cause inconsistent half-rewrites.

## Should This Skill Still Exist

Answer this before scoring anything, because the eleven dimensions all assume the answer is yes. Run the without-skill arm of the eval, not just the with-skill arm, then take the keep, merge, or retire decision in `capability-delta.md`. A skill loses value with no edit as failures get fixed upstream, and nothing else in this protocol asks whether it still earns its place.

## Module Lens

Treat every skill, reference, and section as a module with an interface (its load condition) and a body. Five collection rules, so the next audit repeats them:

1. **Deletion test per skill, reference, and section.** Delete it in your head. If the agent would do the same thing anyway, or a sibling already says it, it was a pass-through: cut it. If it would reappear across prompts or siblings, it earns its keep.
2. **A gotcha stays in SKILL.md only if it fires before its reference loads.** Otherwise it lives in the reference only. The same fact in SKILL.md and in a reference that always loads is paid twice.
3. **Files that never load during a task live in `evals/` or `maintenance/`, never in `references/`.** Evaluation scenarios go to the skill's `evals/`; Sources, Rejected, and provenance sections go to `maintenance/sources/<skill>.md`.
4. **One owner per fact across the collection; siblings point.** Canonical owners: the tells list is `ghostwriter` `references/tells.md`; enforcement order is `agent-ready-repo` `references/enforcement-ladder.md`; instruction-file wiring is `agents-md`; worktree isolation is `app-verification` `references/worktree-isolation.md`; copy rule IDs are `product-design`; severity mapping is `ui-design` `references/ship-readiness.md`; running evals and the keep/overfit/regression/within-noise verdicts belong to the `agent-evals` skill (agent-evals repo), and what to change each round to `evaluation-and-iteration.md` here. A script's `--help` or a tool description owns its own flags; SKILL.md points to it rather than restating them.
5. **Descriptions carry triggers first; a sibling edge stays only where routing shows a collision.** Keep a "For X use `other-skill`" clause in the description for a pair that a routing run confuses, or that it would confuse without the clause; move every other edge to the body's IS-NOT line, where it costs nothing until the skill loads. Measure before cutting an edge: the classifier reads these clauses, and removing tidy's "for UI defects use ui-design" sent UI review prompts to tidy on every run.

When unsure whether a cut loses behaviour, keep it and record it as deferred. Never cut floor content: security, accessibility, data integrity, destructive-operation safety.

## Audit Dimensions

Use these dimensions to locate substantive gaps. Score 1-5 when an audit score is requested; otherwise record concrete findings and their resolution. These are the judgement calls, so none of them is scriptable; everything mechanical is already a check.

| # | Dimension | What 5/5 looks like |
|---|-----------|---------------------|
| 1 | Trigger coverage | Name states the task well enough to route alone; third-person description; "Use when..." with quoted user phrases; triggers distinct from siblings' without IS-NOT routing; no longer than it takes to say when it applies |
| 2 | Boundary clarity | IS/IS-NOT opener present and accurate where sibling skills exist |
| 3 | Structure conformity | Pattern matches content; files in pattern-correct folders |
| 4 | Signal density | Every line passes "would removing this cause Claude to make a mistake?"; one term per concept |
| 5 | Gotchas quality | Each gotcha names a concrete command/value and consequence; from observed failures |
| 6 | Freshness | No stale commands, paths, version pins, or model names; frontmatter fields valid for every place the skill is meant to run |
| 7 | Progressive disclosure | Every reference earns its load condition and adds value SKILL.md does not already carry |
| 8 | Workflow integrity | Dependencies clear; a blocked step does not stop the rest; the scope of done stated upfront and the terminal step names observable completion evidence; every stop-for-review step guards a decision that is genuinely the user's |
| 9 | Cross-skill coherence | Related Skills accurate; no trigger overlap with sibling descriptions |
| 10 | Content patterns | Template, examples, and conditional patterns used where they fit; examples confined to style-sensitive output |
| 11 | Constraint calibration | Absolutes confined to safety, data loss, and format contracts; other guidance phrased as an outcome; known-safe loops granted explicitly rather than left to per-step confirmation; no directive duplicating or contradicting the harness, a sibling skill, or a script's own interface |

## Rewrite Procedure

Execute in order: correctness, then triggers, then structure, then deletion, then polish. Reordering causes rework, for example density-cutting a section you later move.

1. **Stale fixes.** Anything contradicting repo AGENTS.md or reality (install commands, paths, rule counts, CLI flags, frontmatter fields the target runtime rejects). Bugs; fix before stylistic work.
2. **Description.** Third-person opener of what it does, capability summary, "Use when..." triggers with quoted user phrases, key use case first, and no longer than that takes. Read it in the listing next to its siblings: if two descriptions could route the same prompt, sharpen each to its own moment of use and put the "for X, use `other-skill`" edge in the IS-NOT line (Module Lens rule 5); a description that claims a whole domain rather than a moment of use gets cut to the moment. Check with a should-trigger and near-miss prompt set, not by rereading.
3. **Boundary opener.** Add or repair the IS/IS-NOT pair after the H1.
4. **Structure.** Apply the decision table below. After a move, update every link and grep all SKILL.md repo-wide for the old path.
5. **Signal-density cut.** Delete lines Claude would do anyway; dedupe SKILL.md/reference overlap; merge near-duplicate sections.
6. **Constraint cut.** Same pass over the same text, different target. Convert absolutes to outcome phrasing, delete rules the current model honors unsupervised, and delete anything an interface, sibling, or the harness already states. Blanket caution ("confirm before each edit", "ask before running anything") is the usual find here: replace it with a restriction on what deploys, sends, or spends, plus an explicit grant for the loop that is safe and the reason it is safe. The other usual find is a review checkpoint ("stop after the first implementation and present it", "wait for approval of the plan") that the current model honors literally and ends the task at. Keep it where the decision is the user's; otherwise delete it and make sure the scope of done in step 8 covers what the checkpoint was implicitly guarding.

   Sweep for the table in "Lines Written for Older Models" (`authoring-tips.md`) in the same pass.

   **Stop condition:** an opinion particular to this repo, team, or product is the skill's payload. Never cut it for being opinionated, only for being wrong or already the model's default. The test is "would Claude do this unprompted", not "is this strongly worded". A skill stripped of its opinions validates clean and helps nobody.

7. **Gotchas.** Rewrite vague warnings into concrete-failure format (command/value plus consequence); delete hypotheticals nobody has observed.
8. **Workflow integrity.** Long workflows benefit from progress tracking. State what the finished state includes before the first step, and have the final step name the command result or artifact that establishes completion.

## Structure Normalization Decision Table

| Situation | Action |
|-----------|--------|
| Supporting .md files at skill root, skill is simple/hub with a tracks table | Keep: sanctioned hub track files |
| Supporting .md files at skill root, any other pattern | Move to `references/`, update all links |
| Multiple rules folders (`rules-arch/` + `rules-ax/` in `ax-audit`), SKILL.md dispatches to each layer explicitly | Keep: sanctioned layered design |
| Multiple rules folders, no explicit dispatch | Consolidate into one `rules/` folder |
| `agents/` folder with subagent prompts dispatched from SKILL.md | Keep: sanctioned |
| A bundle file whose stated load condition is "do not load in normal use" (launcher metadata for external runners, e.g. `agents/openai.yaml`) | Keep: the condition is the point. State it in the reference table so nobody re-litigates it per skill |
| A folder whose only load condition is "when changing this skill" (`evals/evals.json`, fixtures) | Keep, but say so explicitly: it never loads during a user task, so it is not dead weight and not progressive disclosure either |
| File in the folder but never linked from SKILL.md | Link it with a read-when condition, or delete it |

After any rename or move: `grep -rn "<old-path>" <repo>/skills/*/SKILL.md` must return nothing.

## Large Rule-Set Scoping

For rules-based skills with 30+ rule files, don't rewrite every rule. Drift concentrates in SKILL.md, `_sections.md`, and `_template.md`: rewrite those fully, then let `validate.sh` handle the mechanical sweep over the rule files (frontmatter, prefix-to-section match, count reconciliation).

Sample-read roughly 10% of rules per category and deep-rewrite only those that fail on substance. Rewriting a correct rule can only stay equal or get worse.

## Validation

1. `scripts/validate.sh skills/<name>` passes clean. Every mechanical constraint is a check there, so a clean run replaces reading a checklist.
2. Re-score the eleven dimensions; report before/after with files moved and anything deferred.
3. Rerun the evaluations from Phase A and diff against that baseline. Better dimension scores with worse eval results is a regression: dimensions measure form, evals measure behavior. Without the Phase A run there is nothing to diff against, and "the evals pass" says only that the rewrite is not catastrophic.
4. When install behavior changed, smoke-test the edited local source in a disposable target. Installing the remote default branch does not test unpushed edits.
