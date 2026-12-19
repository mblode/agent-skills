# Design Mode

The steps for a new codebase, and the brief they produce.

## Contents

- Steps
- Output template

## Steps

Before any of this, ask whether each surface needs to exist. A module, service, app, or entrypoint that could be a folder in something that already ships is the cheapest architecture decision available, and the only one that stays cheap. Every surface you do accept pays the relationship cost in the surface-area budget (`brief-conventions.md`): name its owner, tests, observability, and deletion path before it goes in the brief.

1. Constraints first: product scope, team size, compliance/security, expected scale, deploy targets, required integrations, and quality bar. A one-line request supplies none of these, so assume the common case, state every assumption in the brief's first section, and invite correction. Ask outright only where a wrong guess would restructure the brief rather than extend it, which in practice is multi-tenancy and whether the API is public.
2. Choose repo shape:
   - `apps/` for deployable surfaces (`api`, `web`, `admin`).
   - `packages/` for shared libraries (`shared`, `ui`, `icons`, `auth`, `proto`).
3. Define backend module interfaces, each naming its enforcement (import-boundary lint or type check):
   - `handler`: transport only.
   - `service`: business orchestration.
   - `dao`: database access only; only DAOs import the db package, and each table has one owning module whose service is the only writer. Query rules are in `api-design.md`, "Data Access".
   - `mapper`: DB/proto/domain transformations.
   - `constants` and `types`: module-local contracts.
4. Define request context and middleware:
   - Carry `tenantId`, `userId`, and `traceId` in an AsyncLocalStorage-backed `RequestContext`, initialized in every entrypoint (RPC, HTTP, jobs, CLI) and read via `getContext()`. A threaded `ctx` parameter grows every signature, and adding one field later touches every call site. The implementation is in `api-design.md`.
   - Require an explicit auth policy per RPC method at registration; a method without one fails registration rather than defaulting to open.
   - Keep auth, logging, errors, and context in shared middleware, not per-handler code.
5. Define frontend boundaries (Next.js App Router default):
   - `app/` holds routing files only (`page`, `layout`, `loading`, `error`, `route`). Domain code lives in `src/modules/<name>/` behind its root files; UI private to one route goes in a `_components/` folder beside its page. A page that grows logic moves it to a module, not to a sibling file in `app/`.
   - Server Components by default; `"use client"` at the interactive leaves. Where a client wrapper needs server-rendered content, pass it in as `children`.
   - Server state in TanStack or Connect Query; client state in component state; MobX only for cross-cutting client state that fits neither. Each piece of data has one owner: server data mirrored into `useState`, or two stores synced with `useEffect`, is the sign that ownership is unclear.
   - `proxy.ts` (Next 16's name for `middleware.ts`) handles redirects, rewrites, and headers. Authorization is decided inside each route handler and Server Function, because a matcher-excluded path skips the proxy and Server Functions post to their page's route.
6. Testing and release:
   - Unit tests stay DB-free; integration/E2E run in parallel with dynamically generated IDs so runs never collide on fixtures.
   - Release in small, complete, reversible vertical slices with a rollback plan per change.
   - A slice is complete only when reliability, error paths, observability, and user-facing states are covered; deferring them to a polish pass is how they never ship.
7. Every contract in the brief names the lint rule, type check, or test that catches its violation, then continue into Harden mode to wire them.

## Output template

Design mode produces this brief. Deepen mode's ranked-opportunity template is in `deepening-existing.md`. Harden mode's output is the wiring itself plus the validation loop's evidence, not a document.

```markdown
# Architecture brief

## Context and constraints
## Repo shape
## Backend module interfaces
## Request context and middleware policy
## Frontend boundaries
## Testing strategy
## Quality bar and surface-area budget
## Rollout and rollback plan
## Open risks and follow-ups
```

**Size the brief to the decisions, not to the template.** Drop any heading the project does not face rather than filling it: a single-tenant internal service with no frontend does not owe you a Frontend boundaries section. Each section carries the decision and the constraint that forced it, not a restatement of the conventions in the references. A brief that pads to nine sections costs the review attention that the two contested decisions needed.
