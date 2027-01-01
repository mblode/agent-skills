# Authoring Tips

What to put in a skill and how hard to say it. The mechanical rules live in `scripts/validate.sh`; this file is the judgement the script cannot make.

## Contents

- Cut Constraints, Keep Opinions
- Lines Written for Older Models
- Judgement Over Rules
- Don't Fight the Harness or a Sibling
- Grant Permission, Don't Just Restrict
- Say Where the Work Ends
- Open with Boundaries (IS/IS-NOT)
- Build a Gotchas Section
- Use the File System for Progressive Disclosure
- Comprehensive Reference Folders
- Reference-as-Spec
- Degrees of Freedom
- Provide a Default, Not a Menu
- Design the Interface, Not the Examples
- Common Content Patterns
- The Name Routes Too
- The Description Field Is For the Model
- Think Through the Setup
- Memory and Storing Data
- Standing Instructions, Not One-Time Steps
- Store Scripts and Generate Code
- On-Demand Hooks
- Composing Skills

## Cut Constraints, Keep Opinions

A skill's value *is* the opinion it encodes: your team's taste, your product's constraints, where your org deviates from defaults, the project facts and procedures the agent lacks. Ground each line in an actual artifact, correction, or observed failure. The deletion target is guardrails and knowledge duplicating the model's own, not strong wording, and it is the section most often misapplied: deleting the opinion leaves a skill that adds nothing.

**Keep:** a specific banned-word list, a dark-first deck rule, a house punctuation style, the exact command or observation that establishes the task's completion.
**Cut:** "write clear prose", "handle errors properly", "use descriptive names", standard conventions (2-space indentation, semicolons), "double-check your answer".

Instructions for behavior the model already has do not sit there inertly: they compound with what it already does and push it past useful. "Run the tests before you finish" buys nothing on the first run of a model that verifies unprompted and produces redundant runs after it. Remove these in a static simplification pass; claim unchanged output quality only after a behavioral comparison.

An external check is not this. "Run the test suite and quote the output" and "watch the check fail, then pass" produce evidence the model cannot generate by reasoning, so they stay. The line between the two is whether the instruction names which check and what result counts.

Three levers skew long by default and are worth setting deliberately:

- **Calibrate the length of artifacts the skill writes to disk.** Reports, plans, briefs, and docs run long, and a fixed output template invites filling every section instead of dropping the ones the task does not need. Say that length follows the work, not the template. This is a real opinion, unlike "write concisely", which the model already believes it is doing.
- **Write the quiet form of commands the skill tells Claude to run.** `bun run test`, `git log`, and a full build dump hundreds of lines that get re-sent every remaining turn. Prefer `--reporter=dot`, `--quiet`, or `tail`.
- **Leave orchestration to the host.** Specify independent work and expected results where delegation adds value. Do not prescribe a fixed agent count, a model override, or repeated review rounds for every task.

**Test:** for each line, "would removing this cause a mistake?" and "would the model do this unprompted?", never "is this strongly worded?"

## Lines Written for Older Models

Current models follow instructions closely, so a leftover line changes behavior instead of being ignored. Look for these, and change broad style, formatting, and frontend rules one at a time against the same tasks, because some of them are the house opinion:

| Line | Why it hurts now | Do instead |
|---|---|---|
| "Think carefully", "think step by step" | Effort settings control depth | Delete |
| "Write out your reasoning", a `reasoning` field in the output | Duplicates the thinking, and recent Claude models can refuse it | Ask for a short explanation of the result, or the evidence |
| "Be concise", "drop articles", "sacrifice grammar" | Output is already shorter, so it turns clipped or loses points | Say who reads it and what they need; ask for full detail where completeness matters |
| A word limit that something enforces | Replies can run slightly over | Keep the check, and ask for about 70% of the limit |
| "Avoid a generic AI look" | Swaps one default style for another | Name the patterns to avoid |
| "Read every reference first", "search exhaustively" | Recent models over-read unprompted | Give each file a load condition; keep full reads where coverage is the job |
| "Use a subagent for each step" | Costs tokens whether or not the work splits | Say which pieces are independent |
| `CRITICAL: YOU MUST` | Over-applied on the cases it does not fit | State the rule plainly with its reason |

A calculation is the exception to cutting process: ask for the working before the number when someone relies on it, or compute it in a script.

## Judgement Over Rules

Absolutes earn their place in a narrow set of cases: safety, data loss, format contracts, and rules Claude has been observed to break. Everywhere else, state the outcome and let surrounding context pick the path.

The reason is asymmetric cost. A rule that is wrong on one prompt in ten still gets followed on that prompt, and the model cannot tell that this is the case where you would have wanted it to pivot. Guidance that names the goal survives the exception; a prohibition does not.

**Rule:** "Default to writing no comments. Never write multi-line comment blocks."
**Outcome:** "Write code that reads like the surrounding code: match its comment density, naming, and idiom."

The second is shorter, has no exception list to maintain, and gets a densely commented file right without being told about it.

## Don't Fight the Harness or a Sibling

Before adding a directive, check whether the harness already does it, a sibling skill owns it, or the repo AGENTS.md states it. Overlapping instructions in one context ("leave documentation as appropriate" against "DO NOT add comments") make the model reconcile before it can act, and reconciliation is paid on every invocation.

Route instead of restate: name the sibling in the IS-NOT line, and resolve precedence in advance where a clash is likely. `tidy` states that repository conventions override its defaults when they conflict. The model is told who wins rather than left to arbitrate.

## Grant Permission, Don't Just Restrict

A skill's authority envelope has two sides and most skills write only one. "Ask before applying the migration" is a restriction. "The local suite runs against disposable fixtures and cannot reach production, so run it, fix the failures your change caused, and rerun without checking in" is a permission, and it is the side that usually goes unwritten.

The cost of the missing half is not neutral. An agent with no stated permission pauses at every step that looks consequential, which turns a five-minute loop into five round trips and strands the workflow half-done when nobody answers.

Grant the permission with the reason it is safe, not just the verb. The reason is what lets the agent extend the grant to the next case that matches and withhold it from the one that does not; "run the tests" does not survive contact with a suite that suddenly has a staging credential in it, and "the fixtures are disposable and there is no production access" does.

Keep restricting what earns it: anything that deploys, sends, spends, or writes outside the working tree. Blanket caution written defensively against a weaker model ("confirm before every file edit", "never run a command without approval") now buys nothing and costs a turn each time it fires.

## Say Where the Work Ends

Name the full scope of done in the same breath as the task, because the verb does not carry it. "Implement the change" and "implement the change, run the affected tests, and fix what the change broke" stop in different places, and an agent reading the first one is not wrong to hand back a passing-looking diff it never ran.

This is not the same as completion evidence. Evidence says how anyone knows the work finished; scope says what finishing includes. A skill wants both, and they are usually one sentence apart.

For work that spans passes, say what each pass covers and what ends the loop. Prefer a condition ("repeat until `validate.sh` reports no FAIL") over a count, unless the count is the actual contract. If the skill wants exploration past a first working version, say what to explore and where it stops; "keep going" without a stop is as unactionable as no scope at all.

Audit every stop-for-review step the same way. Current frontier models honor "present the plan and wait" or "stop after the first implementation for review" literally, and the workflow ends there whether or not anyone is reviewing. Keep a checkpoint only where the decision is genuinely the user's (a destructive step, a spend, a design fork the skill cannot resolve); everywhere else, state the scope of done and let the workflow run to it. A checkpoint carried over from a model that needed reining in is the mirror image of blanket caution, and it costs the same turn.

Four more places where a run ends early or goes wrong, worth a sentence when the workflow can hit them:

- **Partial blockers.** A missing login or tool blocks the steps that need it, not the task. Finish the rest, then report what was not done and why.
- **Substitutions.** Changing approach within scope is the agent's call. Delivering a different result from the one requested is the user's, so check first.
- **Earlier notes.** A handoff, a saved plan, or another agent's warning is something to check against the current state, not a fact or an order. An approval the user must give stays a rule; say so, and enforce it with a hook or permission where the host has one.
- **Slow checks.** Say which suites are independent so they can run at the same time. Never offer skipping one as the way to save time.

## Open with Boundaries (IS/IS-NOT)

When sibling skills exist or scope creep is likely, open the body (right after the H1 intro) with a bold IS/IS-NOT pair to prevent wrong-skill routing and scope creep.

```markdown
- **IS:** producing a self-contained brief another agent can execute without clarification.
- **IS NOT:** doing the task itself, or planning work you will execute in this session.
```

Name the sibling to route to in the IS-NOT line ("use `agents-md`"). Skip it when a skill has no neighbors and unmistakable scope; it would just restate the description.

## Build a Gotchas Section

The highest-signal content in any skill. Build from real failure points Claude hits.

- Place near the end of SKILL.md ("Gotchas" or "Anti-patterns"), as short scannable bullets, not paragraphs
- Ground each in an observed failure, not a hypothetical
- Name the concrete command, value, or path and the consequence of getting it wrong; a warning without a consequence reads as optional
- Update over time as new failure modes appear

**Good:** "Don't use the brand domain for tenant subdomains; reputation damage from one tenant affects all"
**Bad:** "Be careful with domain naming" (too vague, no reason given)

## Use the File System for Progressive Disclosure

A skill is a folder, not one file: treat the file system as context engineering. List the files and Claude loads them when relevant.

- `references/`: deep-dive docs loaded on demand
- `scripts/`: executable utilities Claude composes
- `assets/`: template files to copy and adapt
- `examples/`: usage examples and snippets
- `rules/`: categorized rule files for audit/lint skills

SKILL.md is a map to that tree, not a repository of everything the domain knows. A reference nothing ever loads is dead weight, and a SKILL.md that inlines what a reference should hold is paid for on every invocation: reading a skill spends context, brings compaction closer, and adds guidance that may not apply to this task. For a skill with several workflows, make SKILL.md a router: the mode choice, the shared contract, and a pointer per workflow, with each workflow's body in its own file so the model reads the one it needs and none of the others.

## Comprehensive Reference Folders

For broad domains (a design system, a full CLI surface, a style guide), many small focused files beat a few monoliths. Full treatment, the `index.md` map, and the 40-file design-system example are in the comprehensive-reference variant in `skill-patterns.md`.

## Reference-as-Spec

The highest-fidelity reference is code. An existing implementation, a test suite, or a vendored library in another language communicates a contract better than prose describing the same contract, because it cannot be vague and it cannot drift from itself.

When a skill needs Claude to match a contract, point at the code and interrogate only the deviations. `planning` does this with its reference-as-spec probe: it asks whether existing code, a library, or a site already does this the way the user wants, then treats those semantics as the spec. Prefer, in order: the code itself, a test suite that pins its behavior, then prose.

## Degrees of Freedom

Match specificity to task fragility. Over-constraining open work makes the skill brittle; under-constraining fragile work loses determinism. Narrow bridge with cliffs: hand over exact steps. Open field: point a direction.

- **High freedom** (multiple valid approaches, context picks the path): prose. "Review the code for bugs, readability, and adherence to project conventions."
- **Medium freedom** (preferred pattern, variation acceptable): pseudocode or a parameterized signature.
- **Low freedom** (fragile, consistency-critical, or destructive): the exact command.

```bash
python scripts/migrate.py --verify --backup
```

Prescriptive for: format contracts, safety constraints, naming conventions, API schemas, migrations. Flexible for: implementation approach, code structure, tool selection.

**Railroading:** "Use exactly this signature: `async function fetchUser(id: string): Promise<User>`"
**Flexible:** "Fetch functions return typed promises and accept string IDs"

## Provide a Default, Not a Menu

When several tools or libraries could work, pick one and show it; listing every option forces Claude to choose with no basis and bloats the skill. Add an escape hatch only for the known exception.

**Bad:** "You can use pypdf, or pdfplumber, or PyMuPDF, or pdf2image."
**Good:** "Use pdfplumber for text extraction. For scanned PDFs requiring OCR, use pdf2image with pytesseract instead."

## Design the Interface, Not the Examples

For anything with a callable surface (a `scripts/` utility, `config.json`, rule filenames), spend the tokens on the interface rather than on usage examples. Expressive parameter names and enums communicate intent while leaving the exploration space open; a worked example narrows it to the case you happened to write.

One line of behavioral instruction attached to an interface outperforms a usage block. A status enum of `pending`, `in_progress`, `completed` plus "keep exactly one item in_progress" fully defines a todo tool with no example at all. In this skill, `validate.sh --all` needs no example because the flag says what it does.

## Common Content Patterns

Three patterns recur. Name them explicitly when reaching for one.

### Template pattern

A fixed or flexible output format for consistent results. **Strict** when the format is a contract ("use this exact template; downstream parsing depends on it"); **flexible** when a starting point ("sensible default; adjust sections as needed").

```markdown
# [Title]

## Executive summary
[One paragraph]

## Key findings
- Finding 1
```

### Examples pattern

Examples narrow the exploration space, which is exactly what you want when output style *is* the deliverable: commit messages, copy, changelog entries. Give 2-3 input/output pairs there, because style is faster to show than to describe.

Do not reach for it to teach an interface or to cover input Claude must adapt to. Narrowing then works against you: the model pattern-matches your example instead of reading the situation. See "Design the Interface, Not the Examples".

### Conditional workflow pattern

Route through decision points instead of listing every path upfront.

```markdown
Determine modification type:
- Creating new content? → Follow "Creation workflow" below
- Editing existing content? → Follow "Editing workflow" below
```

Push large branches into separate reference files so SKILL.md stays scannable.

## The Name Routes Too

Codex CLI 0.176.0 and later lists only each skill's name and location by default ([OpenAI, Build skills](https://learn.chatgpt.com/docs/build-skills), read January 2027), and Claude Code keeps every name when it drops descriptions over budget. So the name has to say what the skill does.

- Name the task or the artifact: `write-release-notes` routes, `release` does not. Two siblings whose names both fit a prompt will be confused, whatever their descriptions say.
- Put the handoff in the body's IS-NOT line as well. With names only, the wrong sibling loads first, and that line is what sends the task on.
- Test it: run the routing prompts against a listing of names and paths, beside the normal run.
- Renaming a published skill leaves the old copy installed and breaks prompts that call it by name. Rename when the name-only run shows a real miss and the owner agrees, and record the old name in `maintenance/retired-names.tsv`. Otherwise, tell Codex users to set `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml` and restart.

## The Description Field Is For the Model

Where the host lists descriptions, the model scans them all to decide relevance. It is a trigger description, not a human summary.

- Optimize for the words users say when they need the skill: action verbs and domain nouns the model routes on
- Add quoted user phrases: `"how do I..."`, `"build a..."`, `"fix my..."`
- Structure: `[Does what] for/using [domain]. [Covers what]. Use when [specific trigger phrases].` Add a sibling edge ("For X use `other-skill`") only for a pair that a routing run confuses; every other edge belongs in the body's IS-NOT line (Module Lens rule 5 in `improving-existing-skills.md`).
- Front-load. Hosts have different listing budgets and truncation policies. The 1024-character spec limit is a ceiling, not a target; a description that states its key use case in the first sentence survives trimming, one that saves the triggers for the end does not.
- Undertriggering is the common failure, so lean pushy: name the contexts where the skill applies even when the user did not ask for it by name. Use near-miss evaluations to tighten scope when it overtriggers; invocation-control fields are host-specific.
- Lean pushy on situations, not on domain nouns. A trailing category list ("use when working with databases, queries, models, or persistence") looks like broad coverage and behaves like noise: it matches every adjacent prompt and starves the sibling that should have won. The same words spent on the moment of use ("use when adding or changing a migration, or reviewing its rollout") route more often and collide less.
- As short as it can be while still saying when it applies. Every installed description is in every session's context, and a host over its budget shortens or drops some of them, so a long description can cost a neighbor its trigger. Pushy means naming the moment of use, not adding clauses.
- Read the description against its siblings as one listing, the way the model sees it. Two descriptions that could both claim a prompt, or one that over-emphasizes its own applicability, load a skill that does not help the task, and neither problem is visible from inside a single file.

**Weak:** "Provides architecture guidance for multi-tenant platforms"
**Strong:** "Provides architecture guidance for multi-tenant platforms on Cloudflare or Vercel. Use when defining domain strategy, tenant identification, isolation, routing, or asking 'how do I support multiple tenants' or 'build a white-label platform'."

## Think Through the Setup

Some skills need user-specific context first. Store it in a `config.json` in the skill directory rather than re-asking every session: Step 1 checks for the config, gathers missing values via AskUserQuestion, and later steps consume it. A reinstall overwrites the folder, so this is for values cheap to re-ask, not for state the skill accumulates.

## Memory and Storing Data

Follow the host's memory policy and the user's authorization for persistent personal facts. Do not prescribe automatic memory writes or a universal memory owner.

Store durable task artifacts outside the installed skill directory, where updates may replace files. Use a project location or user-selected path. Host-specific storage substitutions require explicit support; portable skills should resolve a concrete path before writing.

## Standing Instructions, Not One-Time Steps

Put enduring constraints and routing before optional detail. A host reads an invoked skill once and keeps it as a message rather than re-reading the file, so guidance that applies throughout a task must read as a standing instruction, not a step that is over once done. Skill reloads, context retention, and compaction differ by host; do not assume a reference remains available forever. Claude Code, for one, re-attaches only the first 5,000 tokens of each invoked skill after auto-compaction, and the validator holds every body within that so the tail (usually Gotchas) survives.

## Store Scripts and Generate Code

Scripts let Claude spend turns on composition, not reconstructing boilerplate. Ship executables (`.sh`, `.py`, `.ts`) as helper functions to compose, and let Claude generate the wrappers. A data skill shipping `fetch_events()`, `fetch_users()`, and `run_query()` turns each analysis into a few lines of glue. Resolve scripts relative to the installed skill directory. Use `${CLAUDE_SKILL_DIR}` only in a host that documents that substitution.

For paths and permissions, `!` context injection, error handling, constants, plan-validate-execute, runtime, and package dependencies, see the executable-code reference listed in SKILL.md.

## On-Demand Hooks

The `hooks` frontmatter field registers hooks when the skill is invoked and keeps them for the rest of the session (or until the first successful run, with `once: true`). Use it for opinionated safety or observation that should not always run.

- PreToolUse: validate or block tool calls (e.g. block `rm -rf` in a prod skill)
- PostToolUse: observe and log tool results

**Shapes this fits:** a `/careful` skill that blocks destructive commands via a PreToolUse matcher on Bash; a `/freeze` skill that blocks Edit and Write outside one directory during debugging; an `/observe` skill that logs every Bash command to an audit trail. The field is Claude Code-only; see the format reference before adding it to a skill that travels.

## Composing Skills

Composition is name-based; no built-in dependency management. Reference another skill by name and the model invokes it if installed. Document it in a "Related skills" section ("After this workflow, run `skill-name`") and keep each skill on one concern, not duplicating another's.

For a self-contained task the skill hands off every time, `context: fork` with an `agent:` runs the body itself as the subagent prompt with no conversation history; the body must then be a task, not conventions. For a job several skills share, an `agents/` prompt with a cheaper `model:` is the reusable form.
