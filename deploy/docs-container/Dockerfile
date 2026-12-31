FROM node:22-alpine AS build
WORKDIR /build/docs
COPY docs/package.json docs/package-lock.json ./
RUN npm ci
COPY docs/ ./
RUN npm run build

FROM caddy:2-alpine
COPY deploy/docs-container/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /build/docs/dist/ /srv/site/
EXPOSE 80
