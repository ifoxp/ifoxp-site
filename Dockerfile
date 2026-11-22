# Build the static site, then serve it from nginx. The Node stage exists only
# at build time, so the published image carries no toolchain and no source.
FROM node:22-alpine AS build

WORKDIR /build
COPY build.mjs ./
COPY src ./src
RUN node build.mjs

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /build/dist /usr/share/nginx/html
# The 3D islands world in progress, at /dev/ (built beforehand: tools/pcnode.sh run build).
COPY world/dist /usr/share/nginx/html/dev

# Matches the port the tunnel is configured to reach.
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
