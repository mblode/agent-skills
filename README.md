<div align="center">

# Agent Skills

**Nobody ships AI slop on purpose. These skills make sure you don’t.**

UI audits, typography, docs, PR review, and releases. On-demand skills for coding agents.

[![skills.sh](https://skills.sh/b/mblode/agent-skills)](https://skills.sh/mblode/agent-skills)

</div>

## Install

```bash
bunx skills add mblode/agent-skills -g --agent codex claude-code -y
```

Without bun, use `npx` in place of `bunx`.

Codex CLI 0.176.0 and later shows the model skill names without descriptions by default ([OpenAI docs](https://learn.chatgpt.com/docs/build-skills)). These skills route best with descriptions on, so set this in `~/.codex/config.toml`, inside `[features]` if you already have one, and restart Codex:

```toml
[features]
omit_skill_descriptions = false
```

If these help, [star the repo](https://github.com/mblode/agent-skills) so others find them.

Agents: these skills. Humans: [Taste Training](https://blode.co/taste-training), a course on spotting and fixing AI slop. First unit free.

## Skills

### Architecture

- **[codebase-architecture](./skills/codebase-architecture/SKILL.md)**: Design a structure, or deepen an existing one where change has become expensive.
- **[agent-ready-repo](./skills/agent-ready-repo/SKILL.md)**: Builds, audits and hardens guardrails and verification for coding agents: lint and CI gates, legacy markers, docs, and unattended agent jobs. In a monorepo, traces a shared change through the apps that depend on it. Finds recurring mistakes in PR history and proposes the missing checks.
- **[scaffold-nextjs](./skills/scaffold-nextjs/SKILL.md)**: Next.js turborepo with Blode UI, Ultracite (oxlint/shadcn), GitHub, and Vercel.
- **[scaffold-cli](./skills/scaffold-cli/SKILL.md)**: TypeScript CLI package: ESM, tsdown, vitest, changesets, CI.
- **[multi-tenant-architecture](./skills/multi-tenant-architecture/SKILL.md)**: Tenant isolation, routing, and custom domains on Cloudflare or Vercel.

### Design


- **[product-design](./skills/product-design/SKILL.md)**: What the interface should do, before anyone builds it.
- **[ui-design](./skills/ui-design/SKILL.md)**: Visual direction, design-system extraction, Tailwind builds, screenshot to markup, dark mode, responsive, and a React and Next.js UX audit with a ship verdict.
- **[ui-verification](./skills/ui-verification/SKILL.md)**: Runs nine browser probes, reviews before/after captures and suspicious duplicate states, proves the fix cleared, and runs an exploratory pass that tries a finished feature like a real user.
- **[app-verification](./skills/app-verification/SKILL.md)**: Builds and maintains a product's own verify CLI, doctor command, feature map, and worktree isolation, with reusable API checks, checked flow cleanup, and a reproduce-first bug handoff. Call by name.
- **[ui-animation](./skills/ui-animation/SKILL.md)**: Build, review, audit, find, remove, interrupt, speed up or measure motion: springs, gestures, easing, and curves pulled from a screen recording.
- **[typography-audit](./skills/typography-audit/SKILL.md)**: 78 rules: punctuation, fonts, sizing, spacing, hierarchy, pairing.
- **[presentation-creator](./skills/presentation-creator/SKILL.md)**: Decks with a story spine, speaker notes, and a contrast-checked QA pass, as Marp markdown, a web app, or a handoff to pptx.

### Writing

- **[narrative](./skills/narrative/SKILL.md)**: Find the story spine, prototype it for the medium and revise it against a blind audience read.
- **[eli5](./skills/eli5/SKILL.md)**: Explains in the form that fits: plain prose, controlled English modelled on ASD-STE100, diagrams, interactive HTML pages, or narrated explainer videos, with exact technical terms and house vocabulary.
- **[ghostwriter](./skills/ghostwriter/SKILL.md)**: Drafts, edits and critiques messages, posts, copy and docs. Uses private personal or company profiles when available and can learn from your edits.

### Quality

- **[ax-audit](./skills/ax-audit/SKILL.md)**: Agentic experience audit: 24 rules for tool parity, approval gates, and escape hatches, ship verdict.
- **[dx-audit](./skills/dx-audit/SKILL.md)**: Libraries, CLIs, SDKs, npm packages: 38 rules, agent-friendly checks, root-cause findings.
- **[agent-ready-site](./skills/agent-ready-site/SKILL.md)**: Implements AFDocs, Is Agentic, Is It Agent Ready, and agent 404 findings: llms.txt maps, markdown twins, API errors.
- **[seo](./skills/seo/SKILL.md)**: SEO, AEO and GEO audits and fixes, search-demand research, writer briefs, and search, AI visibility, and conversion measurement.
- **[test-audit](./skills/test-audit/SKILL.md)**: Prunes low-value tests across a whole suite to a measured target with coverage held; invoked explicitly for a repo-wide or subsystem-wide campaign.

### Shipping

- **[planning](./skills/planning/SKILL.md)**: Writes and reviews executable plans with repository evidence, vertical slices, and explicit acceptance criteria.
- **[tidy](./skills/tidy/SKILL.md)**: Diff or PR review with file:line findings in confirmed and plausible tiers (bugs, structure, AI slop, security, new-test gating), report-only by default; apply mode lands the fixes and simplifies the diff.
- **[pr-creator](./skills/pr-creator/SKILL.md)**: PRs with short human descriptions, Linear IDs, templates, drafts, tidied commits.
- **[pr-babysitter](./skills/pr-babysitter/SKILL.md)**: Watches an open PR: conflicts, CI, comments. Fixes what it can.
- **[autoship](./skills/autoship/SKILL.md)**: npm releases with changesets: fix loop, CI watch, Version Packages merge, OIDC publish verify.
- **[ci-speedup](./skills/ci-speedup/SKILL.md)**: Finds where changes wait from push to deploy, then fixes the critical path, check placement, merge queue or post-merge revert, flaky tests, and deploy rate, and installs an agentic merge loop on GitHub (no merge queue, post-merge bisect and revert, agent re-lands and repairs), with a ledger.

### Authoring

- **[chat-history](./skills/chat-history/SKILL.md)**: Recover decisions, previous fixes, and context from past AI conversations with fast local search and source evidence.
- **[agents-md](./skills/agents-md/SKILL.md)**: Wires a repo so Claude Code, Codex and Cursor read the same instructions, migrates to native AGENTS.md without Claude wrappers, then audits and refactors instructions with grades and holds them to a size budget.
- **[agent-skills-creator](./skills/agent-skills-creator/SKILL.md)**: Creates and audits skills by their added value, with portable workflows, a validator, and regression scenarios.
- **[save-md](./skills/save-md/SKILL.md)**: Writes a named source as a markdown file the next turn can reread.

## License

MIT

---

Crafted by [<img src="https://blode.co/avatar-circle.png" width="20" align="top" />](https://blode.co) [Matthew Blode](https://blode.co)
