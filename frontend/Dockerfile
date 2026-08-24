# Multi-stage build: compile the static production bundle with Node, then
# serve it with nginx -- never run the Vite dev server in production (no
# HMR websocket overhead, no unminified bundle, no dev-only error overlay
# leaking internals).
FROM node:20-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# VITE_API_BASE_URL is compiled into the static bundle at BUILD time (Vite
# resolves import.meta.env.* during `vite build`, it is not read at
# container runtime) -- so it must arrive as a build ARG, not a `docker
# run -e` / compose `environment:` value. docker-compose.yml passes it via
# `build.args`.
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 5173
