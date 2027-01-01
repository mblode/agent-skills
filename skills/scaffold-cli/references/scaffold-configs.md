# Scaffold Config Templates

## Contents

- [package.json](#packagejson)
- [tsconfig.json](#tsconfigjson)
- [tsdown.config.ts](#tsdownconfigts)
- [.gitignore](#gitignore)
- [LICENSE.md](#licensemd)
- [.changeset/config.json](#changesetconfigjson)
- [.changeset/README.md](#changesetreadmemd)
- [.github/workflows/ci.yml](#githubworkflowsciyml)
- [.github/workflows/npm-publish.yml](#githubworkflowsnpm-publishyml)

---

## package.json

```json
{
  "name": "{{name}}",
  "version": "0.0.1",
  "description": "{{description}}",
  "type": "module",
  "packageManager": "bun@{{bun_version}}",
  "main": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "bin": {
    "{{bin}}": "./dist/cli.js"
  },
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js",
      "default": "./dist/index.js"
    }
  },
  "files": [
    "dist",
    "README.md",
    "LICENSE.md"
  ],
  "scripts": {
    "build": "tsdown",
    "dev": "tsdown --watch",
    "start": "node dist/cli.js",
    "typecheck": "tsc --noEmit",
    "test": "vitest run --passWithNoTests",
    "changeset": "changeset",
    "changeset:version": "changeset version",
    "release": "bun run build && changeset publish"
  },
  "keywords": [],
  "author": "{{author}}",
  "license": "MIT",
  "repository": {
    "type": "git",
    "url": "git+https://github.com/{{repo}}.git"
  },
  "homepage": "https://github.com/{{repo}}#readme",
  "bugs": {
    "url": "https://github.com/{{repo}}/issues"
  },
  "engines": {
    "node": ">=24.11"
  },
  "dependencies": {
    "@clack/prompts": "^1.7.0",
    "commander": "^15.0.0"
  },
  "devDependencies": {
    "@changesets/cli": "^3.0.3",
    "@types/node": "^24.13.3",
    "tsdown": "^0.23.13",
    "typescript": "^7.0.2",
    "vitest": "^4.1.10"
  }
}
```

`ultracite init` (post-scaffold) adds the `ultracite` (pinned exact), `oxlint`, `oxfmt`, and `lefthook` devDependencies plus the `check`, `fix`, and `prepare` scripts, which is why this template omits them.

`{{bun_version}}` is the output of `bun --version`. `oven-sh/setup-bun` in both workflows reads the version from `packageManager`, so CI installs with the bun that wrote `bun.lock`. Without the field it takes the latest release.

Add no `trustedDependencies`. Bun runs install scripts only for packages on its built-in list, which already includes `lefthook`, and defining the field replaces that list instead of extending it.

## tsconfig.json

```json
{
  "compilerOptions": {
    "target": "ES2024",
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "lib": ["ES2024"],
    "types": ["node"],
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "isolatedModules": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist", "**/*.test.ts"]
}
```

`"types": ["node"]` is required: TypeScript 7 no longer loads every `@types` package on its own, and without it `process` and `node:` imports fail the typecheck.

## tsdown.config.ts

```typescript
import { defineConfig } from "tsdown";

export default defineConfig([
  {
    entry: { cli: "src/cli.ts" },
    format: ["esm"],
    platform: "node",
    fixedExtension: false,
    clean: true,
    dts: false,
    sourcemap: true,
    target: "node24",
    banner: { js: "#!/usr/bin/env node" },
  },
  {
    entry: { index: "src/index.ts" },
    format: ["esm"],
    platform: "node",
    fixedExtension: false,
    dts: true,
    sourcemap: true,
    target: "node24",
  },
]);
```

`fixedExtension: false` makes the extension follow the package type, so this `"type": "module"` package gets `.js` and `.d.ts`. tsdown's node-platform default emits `.mjs` and `.d.mts`, and then `bin`, `exports`, and `types` point at files that do not exist. It is the option tsdown documents for this; `outputOptions.entryFileNames` also yields `.js` but tsdown marks `outputOptions` "use with caution", so the template does not use it. After any build, list `dist/` and confirm every path in `bin`, `exports`, `main`, and `types` names an emitted file; `bunx publint` catches a mismatch.

`banner` injects the shebang into `dist/cli.js` at build, which is why `src/cli.ts` carries none.

## .gitignore

```
node_modules/
dist/
*.tsbuildinfo
.env
.env.local
.DS_Store
```

## LICENSE.md

```
The MIT License (MIT)

Copyright (c) {{year}} {{author}}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## .changeset/config.json

```json
{
  "$schema": "https://unpkg.com/@changesets/config@4.0.1/schema.json",
  "changelog": "@changesets/cli/changelog",
  "commit": false,
  "fixed": [],
  "linked": [],
  "access": "public",
  "baseBranch": "main",
  "updateInternalDependencies": "patch",
  "ignore": []
}
```

## .changeset/README.md

```markdown
# Changesets

Run `bun run changeset` to add a changeset when making changes to {{name}}.

This generates a changeset file that describes the change and its semver bump type (patch, minor, or major). Changesets are consumed during release to update the version and generate changelog entries.
```

## .github/workflows/ci.yml

```yaml
name: CI

on:
  push:
    branches:
      - main
  pull_request:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v7
        with:
          fetch-depth: 0

      - name: Setup Bun
        uses: oven-sh/setup-bun@v2

      - name: Setup Node
        uses: actions/setup-node@v7
        with:
          node-version: 24

      - name: Install
        run: bun install --frozen-lockfile

      - name: Changeset Status
        if: github.event_name == 'pull_request'
        run: bunx changeset status --since origin/main

      - name: Lint
        run: bun run check

      - name: Typecheck
        run: bun run typecheck

      - name: Test
        run: bun run test

      - name: Build
        run: bun run build
```

Notes:

- `bun run check` is the ultracite-added lint script; it exists by CI time because post-scaffold `ultracite init` runs before the initial commit.
- `Changeset Status` fails PRs without a changeset on purpose; `fetch-depth: 0` is required for the `--since origin/main` comparison.
- Node stays alongside Bun because the package ships to Node: `vitest`, `tsdown` and the built CLI all run on the version `engines` promises.
- `setup-bun` caches the bun binary, not the packages. If install time matters, add `actions/cache` on `~/.bun/install/cache` keyed on `bun.lock`.
- `--frozen-lockfile` is the `npm ci` equivalent: it fails when `bun.lock` is out of date instead of rewriting it.

## .github/workflows/npm-publish.yml

```yaml
name: Release

on:
  push:
    branches:
      - main
  workflow_dispatch:

permissions:
  contents: write
  pull-requests: write
  id-token: write

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: Set up Bun
        uses: oven-sh/setup-bun@v2
      - name: Set up Node
        uses: actions/setup-node@v7
        with:
          node-version: 24
          registry-url: https://registry.npmjs.org
      - name: Upgrade npm for OIDC trusted publishing
        run: npm install -g npm@latest
      - name: Install dependencies
        run: bun install --frozen-lockfile
      - name: Create release PR or publish
        uses: changesets/action@v2
        with:
          publish-script: bun run release
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

Notes:

- `changeset publish` has no bun publisher: in a bun repo it runs `npm publish`. That is also what makes OIDC work, since `bun publish` rejects `--provenance` and its docs describe token auth only.
- The `npm install -g npm@latest` step stays on purpose: OIDC trusted publishing needs npm 11.5.1 or later.
