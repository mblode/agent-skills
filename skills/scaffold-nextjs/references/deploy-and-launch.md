# Deploy and Launch

## Contents

- [Phase 7: GitHub setup](#phase-7-github-setup)
- [Phase 7: Vercel deployment](#phase-7-vercel-deployment)
- [Phase 8: Pre-launch checklist](#phase-8-pre-launch-checklist)
- [Validation checklist](#validation-checklist)

---

## Phase 7: GitHub setup

From the project root (`{{name}}/`):

```bash
git init
git add -A
git commit -m "initial commit"
git branch -M main
gh repo create {{repo}} --private --source=. --remote=origin --push
```

Use `--public` only when the user asked for a public repo. If they have not asked for a remote or a deployment, confirm before creating the repo or running `vercel --prod`.

Creates the repo and pushes in one step via the GitHub CLI (`gh`). If `gh` is unavailable:

```bash
git remote add origin https://github.com/{{repo}}.git
git push -u origin main
```

`git add -A` is safe here because the tree is fresh and both `.gitignore` files are in place. Confirm `git status` shows no `.next/`, `node_modules/`, or `next-env.d.ts` before committing.

## Phase 7: Vercel deployment

Via the Vercel CLI:

```bash
pnpm dlx vercel --yes
pnpm dlx vercel --prod
```

Or via the dashboard:

1. Go to [vercel.com/new](https://vercel.com/new) and add a new project.
2. Import the GitHub repo (`{{repo}}`).
3. Vercel auto-detects the turborepo, the Next.js app in `apps/web`, and pnpm (from `pnpm-lock.yaml`). To build with the exact pnpm version in `packageManager` rather than the one Vercel infers from the lockfile, set the `ENABLE_EXPERIMENTAL_COREPACK=1` environment variable on the project.
4. Deploy.

Add custom domain `{{domain}}` (dashboard Settings > Domains, or `pnpm dlx vercel domains add {{domain}}`).

On a 404 or wrong app, set the project Root Directory to `apps/web` (dashboard Settings > General > Root Directory) and redeploy; Vercel does not always infer the app location in a fresh turborepo.

Optional, once a second workspace exists: add `apps/web/vercel.json` so Vercel skips builds that turbo can prove did not touch the app.

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "ignoreCommand": "pnpm dlx turbo-ignore"
}
```

`turbo-ignore` exits 0 (skip the build) when no file in the workspace or its dependencies changed since the last deploy. Prefix it with a preview guard (`if [ "$VERCEL_ENV" = "preview" ]; then exit 0; fi;`) only if the project deliberately does not build previews. A root `.vercelignore` listing `.turbo`, `node_modules`, `*.log`, and `.git` trims the upload; excluding `.git` means build-time tools cannot read the commit SHA, so pass `VERCEL_GIT_COMMIT_SHA` to anything that wants a release version.

Never assume `{{name}}.vercel.app` is yours. The namespace is global and first-come, so a name can already point at an unrelated site; use only the alias Vercel confirms for the project.

Verify: `https://{{domain}}` loads the default Next.js page.

### CI

Vercel builds are the only gate otherwise, and a failed production build is found after merge. Add `.github/workflows/check.yml` so every pull request runs the same checks as the hook plus a production build:

```yaml
name: Check

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: pnpm/action-setup@v6
      - uses: actions/setup-node@v7
        with:
          cache: pnpm
          node-version: "24"
      - run: pnpm install --frozen-lockfile
      - run: pnpm run check
      - run: pnpm run build
```

`pnpm/action-setup` must come before `actions/setup-node` (the `pnpm` cache needs the binary) and takes its version from `packageManager`. `--frozen-lockfile` fails the run when `pnpm-lock.yaml` is stale instead of rewriting it. Pin `node-version` to what Vercel's project settings use, and cache `apps/web/.next/cache` between runs if build time matters (the Next.js CI caching guide has the per-provider snippets).

## Phase 8: Pre-launch checklist

### Site URL and metadataBase

Create `apps/web/lib/site.ts` exporting `siteUrl = "https://{{domain}}"` and `siteName`, then set `metadataBase: new URL(siteUrl)` in the root layout's `metadata` export beside `title: { default, template }` and `description`. Every relative `alternates.canonical` and `openGraph.images` value resolves against it, and a relative value with no `metadataBase` is a build error. `seo` fills in the rest of that object after launch.

### Search Console and Bing verification

Add the property for `https://{{domain}}` in Google Search Console and Bing Webmaster Tools before launch, and carry the tokens in `metadata.verification` (`google`, plus `other: { 'msvalidate.01': '...' }` for Bing) rather than a DNS record. Submit `/sitemap.xml` once the first deploy is live.

### security.txt

Create `apps/web/public/.well-known/security.txt` with `Contact:`, `Expires:` (no more than a year out), `Preferred-Languages:`, and `Canonical: https://{{domain}}/.well-known/security.txt`. This is the one dotfile path that survives the static pipeline.

### Favicon

Generate a favicon package from your source image at [RealFaviconGenerator](https://realfavicongenerator.net/). Its Next.js export drops `favicon.ico`, `icon0.svg`, `icon1.png`, `apple-icon.png`, and `manifest.json` into `apps/web/app/`, and the `web-app-manifest-192x192.png` / `web-app-manifest-512x512.png` files into `apps/web/public/`. Next.js turns the `app/` files into `<link rel="icon">` and `<link rel="apple-touch-icon">` tags through its file conventions; nothing goes in `metadata.icons`.

### OG image

Create in `apps/web/app/`:
- `opengraph-image.png` (1200x630, under 8 MB or the build fails)
- `opengraph-image.alt.txt` (one line of alt text; it becomes `og:image:alt`)

Next.js App Router serves the file as both the Open Graph and the Twitter card image via file-based metadata conventions. A separate `twitter-image.png` is redundant: `twitter:image` falls back to the OG image when the file is absent, and a byte-identical duplicate only doubles the payload. Alternatively, generate the card with code (`opengraph-image.tsx` and `ImageResponse` from `next/og`); `seo` covers that pattern and the metadata merge rules that decide whether a page keeps its card.

### Skill handoffs

After deployment, run these skills in order:

1. `seo`: metadata, structured data, sitemap, robots, Core Web Vitals
2. `ui-design` Audit mode: accessibility, typography surface checks, interaction quality, craft polish
3. `ui-animation`: motion easing, timing, gestures, and review rules

## Validation checklist

After all phases, verify:

- [ ] `pnpm run dev` starts from project root (turbo runs apps/web) and the dev overlay reports no instant-navigation insight on the home route
- [ ] `pnpm run build` succeeds with no errors, and `pnpm --filter web start` serves the production build (use a free port with `next start -p <port>` and confirm the server answering is this build: on a taken port the old server keeps answering. Stop only processes you started)
- [ ] `pnpm run check` passes lint, format, and type checks from the root
- [ ] `pnpm exec lefthook run pre-commit --all-files` passes from the root
- [ ] The root holds the only `pnpm-lock.yaml` and `pnpm-workspace.yaml`: none in `apps/web/`, and no `package-lock.json` anywhere
- [ ] The CI workflow ran green on the pushed commit
- [ ] `apps/web/AGENTS.md` ends with the Next-managed `nextjs-agent-rules` block (written on the first `next dev` from a coding agent) and is committed; any duplicate `apps/web/CLAUDE.md` wrapper is removed; the Phase 5.1 Instant Navigations and design-system lint sections (including `ultracite fix` / `ultracite fix --codex`) are present outside those markers
- [ ] `babel-plugin-react-compiler` is not in `apps/web/package.json`; `ultracite` (≥ 7.12), `oxlint` (≥ 1.80), `oxfmt`, `lefthook`, and `@shadcn/lint` are pinned, not `latest`
- [ ] `apps/web/oxlint.config.ts` extends `ultracite/oxlint/{core,next,react,shadcn}` (framework order may vary) and hoists `jsPlugins: shadcn.jsPlugins`. It does not use a hand-rolled `jsPlugins: ["@shadcn/lint"]` plus starter-only `no-restyle` block. `shadcn/no-restyle` stays off for `**/components/ui/**` via the preset (or a matching override when `aliases.ui` is a different path)
- [ ] `metadataBase` is set to `https://{{domain}}` and `metadata.verification` carries the Search Console token
- [ ] `git status` is clean after `pnpm run dev` (no regenerated files left uncommitted)
- [ ] GitHub repo has initial commit pushed
- [ ] Vercel deployment is live at `{{domain}}`
- [ ] Favicon appears in browser tab
- [ ] OG image renders in social card previews (use https://opengraph.xyz to test)
