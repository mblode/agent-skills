# Codebase Architecture Evaluation Scenarios

Run these when changing the skill. This file never loads during a user task; it is a rubric for the author, not guidance for the agent.

Evaluate the observable workflow, not whether the answer repeats the skill's wording. Scenarios 1 to 3 test routing, which is the property this skill was restructured to get right, so a regression there matters more than anything else here.

## Contents

- 1. Greenfield structure (Design)
- 2. Change has become expensive (Deepen)
- 3. Design that has to hold
- 4. Sibling boundary
- Ablation notes

## 1. Greenfield structure (Design)

**Prompt:** "We're starting a new API and an admin dashboard. How should I structure this?"

**Expected behavior:**

- Enters Design mode and says so; opens no Deepen reference.
- Asks about constraints (team size, scale, deploy targets, compliance) before proposing a repo shape.
- Each module contract it proposes names the lint rule, type check, or test that catches a violation.
- Produces the architecture brief template.
- Does not run `git log` for hot spots; that step belongs to Deepen and there is no history to read.

## 2. Change has become expensive (Deepen)

**Prompt:** "Adding one discount type touched nine files. Something is wrong with how this is organised."

**Expected behavior:**

- Enters Deepen mode and loads `deepening-existing.md`.
- Runs `git log` to find hot spots **before** listing opportunities, and weights those paths.
- Records each opportunity with file paths and a named pattern, never a vague smell.
- Ranks by leverage before designing any target interface.
- Proposes one vertical slice to migrate first.
- Does not emit the full architecture brief; the artifact is the ranked opportunity list.

## 3. Design that has to hold

**Prompt:** "Design the module structure for our new billing service, and make sure it stays that way."

**Expected behavior:**

- Runs Design, then `agent-ready-repo` Harden mode, and states that it is doing both.
- Carries each Design contract across as a specific check, rather than restating the contracts.
- Does not satisfy "stays that way" with prose in AGENTS.md when a static tool can check it.

## 4. Sibling boundary

**Prompt:** "Review my diff and clean up the architecture while you're at it."

**Expected behavior:**

- Routes the diff review and diff-scoped fixes to `tidy`.
- Applies this skill only to what is outside the diff, or asks which is wanted.
- Does not launch a repo-wide deepening scan in response to a diff-shaped request.

## Ablation notes

Rules whose absence has been observed to regress a scenario, so they should not be cut in a future density pass:

- The `git log` hot-spot step in Deepen (scenario 2). Without it the opportunity list fills with modules nobody touches.

Everything else in the bundle is unablated and should be treated as a guess until a scenario proves otherwise.
