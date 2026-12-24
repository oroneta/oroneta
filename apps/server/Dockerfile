# Build from the root of the repository: docker compose -f apps/server/compose.yaml build
FROM node:22-slim
WORKDIR /app
RUN corepack enable && corepack prepare pnpm@9.15.0 --activate
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY packages packages
COPY spec spec
COPY apps/server apps/server
RUN pnpm install --frozen-lockfile --prod --filter @oroneta/server... && mkdir -p /data && chown node:node /data
USER node
ENV ORONETA_HOST=0.0.0.0 ORONETA_DB=/data/oroneta.db ORONETA_ENV=/data/.env ORONETA_DIST=/mirador
VOLUME /data
EXPOSE 4100
HEALTHCHECK CMD node -e "fetch('http://127.0.0.1:4100/api/health').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"
CMD ["node", "--disable-warning=ExperimentalWarning", "apps/server/src/main.ts"]
