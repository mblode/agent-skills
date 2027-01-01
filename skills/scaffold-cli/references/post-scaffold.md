# Post-Scaffold Commands

Run in order after all files are generated.

## Contents

- Command Sequence
- Command Notes
- Validation Checklist
- Bootstrap GitHub and npm
- Troubleshooting

## Command Sequence

```bash
cd {{name}}
git init
bunx ultracite@latest init --linter oxlint --integrations lefthook --pm bun --quiet
bun run fix
# Use AGENTS.md directly; no compatibility symlink.
git add .
git commit -m "Initial commit"
```

## Command Notes

- `git init` must precede `ultracite init`: the lefthook integration adds a `prepare: lefthook install` script and runs it immediately; `lefthook install` writes into `.git/hooks` and fails without a repo.
- `ultracite init` runs `bun install` itself (from `--pm bun`), then writes `oxlint.config.ts`, `oxfmt.config.ts`, `lefthook.yml`, and updates `package.json` (adds `check`, `fix`, `prepare: lefthook install` scripts and the `oxlint`/`oxfmt`/`lefthook`/`ultracite` devDeps). `--linter oxlint` is required: under `--quiet` the linter defaults to Biome instead of prompting, so the repo silently lands on the wrong toolchain.
- `bun run fix` formats the generated files, including `LICENSE.md`, to the config `ultracite init` just wrote. Without it the first `bun run check` fails on formatting.
- Keep AGENTS.md as the only shared instruction file.
- The initial commit captures the clean scaffold state, including ultracite-generated files.

## Validation Checklist

Verify every item by running the command and checking its output; do not mark done without the command's evidence.

```text
Validation:
- [ ] `bun run build` succeeds (produces dist/cli.js and dist/index.js, plus dist/index.d.ts)
- [ ] `head -1 dist/cli.js` prints exactly one `#!/usr/bin/env node` shebang
- [ ] `bun run typecheck` passes with no errors
- [ ] `bun run check` passes with no errors
- [ ] `bunx publint` passes
- [ ] `bunx @arethetypeswrong/cli --pack . --profile esm-only` passes
- [ ] `bun run test` passes (0 test files; requires --passWithNoTests in the test script)
- [ ] `node dist/cli.js --version` prints 0.0.1
- [ ] `node dist/cli.js --help` shows the description and lists the `--output` and `--no-input` global options
- [ ] `node dist/cli.js --version | cat` prints 0.0.1 with no ANSI escape codes (color is suppressed when stdout is not a TTY)
- [ ] AGENTS.md exists without a CLAUDE.md wrapper or symlink
- [ ] `grep 'run:' lefthook.yml | grep -vc '{staged_files}'` returns 0: every hook command in the generated `lefthook.yml` is scoped to the staged files, so a commit never rewrites files it did not stage
- [ ] a JSON-only commit passes the hook: `bunx lefthook run pre-commit --file package.json` exits 0 (this is the changesets-bot release path; `touch` plus `git add` stages nothing on an unchanged file, so the hook would skip and prove nothing)
- [ ] `bun.lock` exists and no other lockfile does (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`)
- [ ] `.github/workflows/ci.yml` and `.github/workflows/npm-publish.yml` exist
- [ ] `skills/{{bin}}/SKILL.md` has frontmatter with name and description
- [ ] `grep -rn '{{[a-z]' --exclude-dir=node_modules --exclude-dir=.git .` returns nothing (no leftover template placeholders; the pattern skips the `${{ secrets... }}` syntax in workflows)
```

## Bootstrap GitHub and npm

Only once the user has authorized it, and only for what they authorized. Ask public or private if they have not said; npm provenance needs a public repo.

1. Create and push the repo:

   ```bash
   gh repo create {{repo}} --public --source=. --remote=origin --push   # or --private
   ```

2. Let Actions open the Version Packages PR (an org setting can override this):

   ```bash
   gh api -X PUT repos/{{repo}}/actions/permissions/workflow -F can_approve_pull_request_reviews=true
   ```

3. Publish 0.0.1 once by hand so the package exists. The user signs in to npm and enters any one-time code:

   ```bash
   bunx npm login
   bun run build && bun publish --access public
   ```

4. On npmjs.com, the user opens the package's settings and adds a trusted publisher: GitHub Actions, repository `{{repo}}`, workflow `npm-publish.yml`.
5. Evidence: a green CI run on the pushed commit, and `npm view {{name}} version` printing `0.0.1`.

## Troubleshooting

- `ultracite init` fails or hangs: re-run without `--quiet` to see the blocking prompt, answer interactively, then continue.
- Claude Code requires its built-in agents-md mod enabled with an AGENTS.md-loading mode; use the agents-md skill if instructions do not load.
- The CLI or a build tool fails on an old Node: check `node --version` is at least 24.11. Bun does not enforce `engines`, so the install succeeds on a Node the package does not support.
- `bun run build` fails in `rolldown-plugin-dts` with `Cannot read properties of undefined (reading 'useCaseSensitiveFileNames')`: the installed `tsdown` predates TypeScript 7 support. Use `^0.23.13` or later; do not downgrade TypeScript.
- `bun run build` fails with unresolved imports: every relative import needs a `.js` extension (NodeNext requires them even for `.ts` sources).
- `bun run test` exits 1 with "No test files found": the test script is missing `--passWithNoTests`. `bun test` (no `run`) is a different command: it starts Bun's own test runner and ignores the script.
- `git commit` blocked by a hook, with real lint errors in the output: lefthook is active from `ultracite init`; run `bun run fix` and retry rather than bypassing with `--no-verify`.
