# syntax=docker/dockerfile:1
# The Next.js web app.
ARG NODE_VERSION=24
ARG MIRROR=docker.io

FROM ${MIRROR}/library/node:${NODE_VERSION}-alpine AS base
RUN apk add --no-cache libc6-compat && npm install --global pnpm@12.14.0
WORKDIR /repo

FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY masir-web/package.json masir-web/
COPY packages/ts-config/package.json packages/ts-config/
COPY packages/ui/package.json packages/ui/
# The copied manifests already select the app and its workspace dependencies.
RUN --mount=type=cache,id=pnpm,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile

FROM deps AS build
COPY packages ./packages
COPY masir-web ./masir-web
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm --filter "./masir-web" build

FROM ${MIRROR}/library/node:${NODE_VERSION}-alpine AS runtime
# Refresh BusyBox and its matching applets without changing the Node runtime.
RUN apk add --no-cache --upgrade 'busybox>=1.38.0-r12'
LABEL org.opencontainers.image.source="https://github.com/resana-ai/masir" \
      org.opencontainers.image.vendor="Resana AI" \
      org.opencontainers.image.licenses="MIT"
ENV NODE_ENV=production ENVIRONMENT=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
WORKDIR /app
# Standalone Next.js uses Node directly. Keep package managers in the build stages only.
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack \
        /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack \
        /usr/local/bin/yarn /usr/local/bin/yarnpkg /opt/yarn* \
    && node --version \
    && addgroup -S -g 10001 app && adduser -S -u 10001 -G app app
COPY --from=build --chown=10001:10001 /repo/masir-web/.next/standalone ./
COPY --from=build --chown=10001:10001 /repo/masir-web/.next/static ./masir-web/.next/static
COPY --from=build --chown=10001:10001 /repo/masir-web/public ./masir-web/public
USER 10001
EXPOSE 3000
CMD ["node", "masir-web/server.js"]
