# Scaffold Source Templates

## Contents

- [src/cli.ts](#srcclits)
- [src/index.ts](#srcindexts)
- [src/types.ts](#srctypests)
- [AGENTS.md](#agentsmd)
- [README.md](#readmemd)
- [skills/SKILL.md](#skillsskillmd)

---

## src/cli.ts

No shebang here: tsdown's `banner` injects it at build; a source shebang would double it in `dist/cli.js`.

The entry ships agent-friendly defaults: a global `--output text|json`, `--no-input`, a stdout data / stderr log split, and a top-level handler that prints a JSON error envelope with a non-zero exit in json mode. Per-command patterns (input validation, dry-run, confirmation, schema) live in `references/agent-friendly-cli.md`; copy them in as commands are added.

```typescript
import { createRequire } from "node:module";
import { styleText } from "node:util";

import { Command } from "commander";

// stdout carries data only; stderr carries logs, progress, and human hints.
const isInteractive =
  Boolean(process.stdout.isTTY) && !process.env.NO_COLOR && !process.env.CI;

// Read at runtime, so `changeset version` bumps are reported without a source edit.
const { version } = createRequire(import.meta.url)("../package.json") as {
  version: string;
};

const program = new Command();

program
  .name("{{bin}}")
  .description("{{description}}")
  .version(version)
  .option("--output <format>", "output format: text or json", "text")
  .option("--no-input", "never prompt; fail if a required value is missing");

// Register commands here
// import { registerExampleCommand } from "./commands/example.js";
// registerExampleCommand(program);

try {
  await program.parseAsync();
} catch (error: unknown) {
  const message = error instanceof Error ? error.message : String(error);
  if (program.opts().output === "json") {
    process.stdout.write(
      JSON.stringify({ error: true, code: "UNEXPECTED", message, details: {} })
    );
  } else {
    const label = isInteractive ? styleText("red", "Error:") : "Error:";
    process.stderr.write(`${label} ${message}\n`);
  }
  process.exitCode = 1;
}
```

## src/index.ts

```typescript
// Public API exports
export type { OutputFormat } from "./types.js";
```

## src/types.ts

```typescript
// Shared type definitions
export type OutputFormat = "text" | "json";
```

Both files export something from the start because the lint preset rejects a file that holds only comments.

## AGENTS.md

AGENTS.md is the shared instruction file; no CLAUDE.md symlink is needed.

```markdown
# {{name}}

{{description}}

## Commands

\`\`\`bash
bun install        # setup (requires Node >= 24.11)
bun run build      # tsdown, outputs to dist/
bun run dev        # tsdown --watch
bun run test       # vitest run --passWithNoTests
bun run typecheck  # tsc --noEmit
bun run fix        # ultracite fix: format + lint autofix
bun run check      # ultracite check: lint (CI)
\`\`\`

## Architecture

\`\`\`
src/
  cli.ts              # Commander entry point
  index.ts            # Public API exports
  types.ts            # Shared type definitions
\`\`\`

## Gotchas

- **bun only**: `bun.lock` is the lockfile and `packageManager` pins the bun version. Do not run `npm install`, `pnpm` or `yarn`; a second lockfile splits CI and release tooling.
- **`bun run test`, not `bun test`**: the second starts Bun's own test runner and skips Vitest.
- **ESM only**: This project uses `"type": "module"`. Use `.js` extensions in imports (e.g., `import { foo } from "./foo.js"`); extensionless imports fail the NodeNext typecheck.
- **Dual build**: `tsdown.config.ts` produces two entry points, `cli.js` (with shebang) and `index.js` (with .d.ts). Do not merge them, and do not add a shebang to `src/cli.ts`.
- **Linting via ultracite**: Run `bun run fix` (autofix) or `bun run check` (CI lint) instead of calling oxlint or oxfmt directly.
- **Git hooks via lefthook**: The `prepare` script runs `lefthook install` on every `bun install`; no manual hook setup.
- **No chalk/ora**: Use `import { styleText } from "node:util"` for colors (stable in Node 22.13+) and the `@clack/prompts` spinner for progress indicators.

## Agent invariants

- Prefer `--output json` for machine-readable output; the default `text` is for humans and strips to plain when piped.
- The CLI never prompts when stdin is not a TTY. Pass `--no-input` and provide every value as a flag.
- Every mutating command you add supports `--dry-run`; run it first. Destructive ones require `--yes` when stdin is not a TTY.
- Exit codes: 0 on success, non-zero on failure. In `--output json` mode, errors print a `{ error, code, message, details }` envelope on stdout.
- The core logic lives in `src/index.ts` and can also back an MCP server; keep CLI-only concerns in `src/cli.ts`.
```

## README.md

```markdown
# {{name}}

{{description}}

## Installation

\`\`\`bash
npm install -g {{name}}
\`\`\`

Or use directly with npx:

\`\`\`bash
npx {{name}} --help
\`\`\`

## Usage

\`\`\`bash
{{bin}} --help
\`\`\`

## Programmatic API

\`\`\`typescript
import {} from "{{name}}";
\`\`\`

## Usage with AI Agents

Add the skill to your AI coding assistant:

\`\`\`bash
npx skills add {{repo}}
\`\`\`

This works with Claude Code, Codex, Gemini CLI, GitHub Copilot, Goose, OpenCode, and Windsurf.

## Requirements

- Node.js >= 24.11

## License

[MIT](LICENSE.md)
```

## skills/SKILL.md

Create at `skills/{{bin}}/SKILL.md`, frontmatter and body in one file:

```markdown
---
name: {{bin}}
description: {{description}}. Use when the user wants to use {{bin}}, run {{bin}} commands, or asks about {{name}} features.
---

# {{name}}

{{description}}

## Commands

| Command | What it does |
|---------|-------------|
| `{{bin}} --help` | Show available commands and options |
| `{{bin}} --version` | Show version number |
| `{{bin}} --output json` | Emit machine-readable JSON instead of text |
| `{{bin}} --no-input` | Never prompt; provide every value as a flag |

## Invariants

- Data goes to stdout, logs and progress to stderr.
- Exit code is 0 on success, non-zero on failure.
- Where a command changes state, run it with `--dry-run` before executing.
```
