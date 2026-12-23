FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# The public address, for absolute link-preview tags (scripts/social-meta.ts). Not a secret; empty leaves them relative.
ARG SITE_URL=
ENV SITE_URL=$SITE_URL
RUN npm run build

# Static files only: the API (including the browser routes under /api) is the Flask service.
FROM caddy:2-alpine AS run
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
EXPOSE 3000
