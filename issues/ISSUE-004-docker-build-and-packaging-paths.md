# ISSUE-004: Next.js Container Build Failures (Missing Lockfile & Invalid Standalone Paths)

**Status**: Closed  
**Severity**: HIGH  
**Domain**: Docker / Packaging / CI  
**Impacted Components**: `deploy/docker/next.Dockerfile`, `deploy/docker/python.Dockerfile`, `docker-bake.hcl`  

---

## 1. Description & Summary

When executing container image builds with `docker buildx bake` or building `deploy/docker/next.Dockerfile`, the build fails due to two distinct defects:
1. `deploy/docker/next.Dockerfile` executes `pnpm install --frozen-lockfile`. However, the repository only contains an npm lockfile (`package-lock.json`); there is **no `pnpm-lock.yaml`**. `pnpm` immediately throws `ERR_PNPM_NO_LOCKFILE`.
2. Even if dependencies are installed, the standalone runtime copy in `deploy/docker/next.Dockerfile` specifies:
   ```dockerfile
   COPY --from=builder --chown=10001:10001 /app/masir-web/.next/static ./apps/${APP}/.next/static
   COPY --from=builder --chown=10001:10001 /app/masir-web/public ./apps/${APP}/public
   CMD ["sh", "-c", "exec node apps/${APP}/server.js"]
   ```
   However, `masir-web` is located in the repository at `/masir-web`, **not** `/apps/masir-web`. When Next.js builds in standalone mode, its output does not create an `apps/` directory hierarchy. The runtime container crashes on boot with:
   ```
   Error: Cannot find module '/app/apps/masir-web/server.js'
   ```
3. Furthermore, two competing sets of Dockerfiles exist in the repository:
   - `deploy/docker/next.Dockerfile` and `deploy/docker/python.Dockerfile`
   - `docker/api.Dockerfile`, `docker/planner.Dockerfile`, and `docker/web.Dockerfile`
   This creates confusion across CI workflows, `docker-bake.hcl`, and local development.

---

## 2. Root Cause Analysis

- The `deploy/docker/next.Dockerfile` was copied from the generic Resana platform template (`apps/web` structure with `pnpm`) without adapting to Masir's actual directory layout (`masir-web/` with `npm`).
- Next.js standalone mode generates a `server.js` file at the root of `.next/standalone/masir-web/server.js` or `.next/standalone/server.js`. Pointing `CMD` to `apps/${APP}/server.js` guarantees runtime failure.

---

## 3. Evidence from `deploy/docker/next.Dockerfile`

```dockerfile
# deploy/docker/next.Dockerfile (lines 9-12)
COPY package.json pnpm-lock.yaml* pnpm-workspace.yaml* ./
COPY masir-web/ ./masir-web/
RUN pnpm install --frozen-lockfile      # <-- FAILS: No pnpm-lock.yaml exists in repo

# lines 27-34
COPY --from=builder --chown=10001:10001 /app/masir-web/.next/standalone ./
COPY --from=builder --chown=10001:10001 /app/masir-web/.next/static ./apps/${APP}/.next/static
COPY --from=builder --chown=10001:10001 /app/masir-web/public ./apps/${APP}/public

CMD ["sh", "-c", "exec node apps/${APP}/server.js"]  # <-- CRASHES: Path does not exist
```

---

## 4. Impact

- `make build` and `docker buildx bake` fail during CI/CD image generation.
- Production images pushed to GHCR will crash immediately in Kubernetes upon pod startup with CrashLoopBackOff.

---

## 5. Recommended Remediation

1. **Option A (Adopt Standard pnpm Workspace)**:
   - Generate `pnpm-lock.yaml` by running `pnpm import` or `pnpm install`, commit `pnpm-lock.yaml`, and restructure directories into `apps/web/` if conforming strictly to the template.
2. **Option B (Standardize `deploy/docker/next.Dockerfile` for Current Repo Layout)**:
   - Adapt `next.Dockerfile` to use npm or corepack, and correct standalone paths:
   ```dockerfile
   FROM node:24-alpine AS base
   WORKDIR /app
   COPY package*.json ./
   COPY masir-web/package*.json ./masir-web/
   RUN npm ci

   COPY masir-web ./masir-web
   ENV NEXT_TELEMETRY_DISABLED=1 NODE_ENV=production
   RUN npm run build --workspace=masir-web

   FROM node:24-alpine AS runtime
   WORKDIR /app
   ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
   RUN addgroup -g 10001 app && adduser -u 10001 -G app -s /sbin/nologin -D app
   COPY --from=base --chown=10001:10001 /app/masir-web/.next/standalone ./
   COPY --from=base --chown=10001:10001 /app/masir-web/.next/static ./masir-web/.next/static
   COPY --from=base --chown=10001:10001 /app/masir-web/public ./masir-web/public
   USER 10001:10001
   EXPOSE 3000
   CMD ["node", "masir-web/server.js"]
   ```
3. Remove redundant duplicate Dockerfiles in `docker/` once `deploy/docker/` is verified.

---

## 6. Resolution Summary

- **Resolved In**: Group 3 implementation (DevOps & Packaging).
- **Status**: **CLOSED**
- **Changes**:
  1. Updated `deploy/docker/next.Dockerfile` to use standard Node.js alpine and `npm install` aligned with the repository's npm package manager layout.
  2. Fixed standalone copy paths and command (`CMD ["node", "server.js"]`) ensuring container boots without missing module errors.
