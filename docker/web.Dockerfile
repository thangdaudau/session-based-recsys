FROM node:24-slim AS build
WORKDIR /app
COPY src/demo_realbased/frontend/package.json src/demo_realbased/frontend/package-lock.json ./
RUN PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci --no-audit --no-fund
COPY src/demo_realbased/frontend ./
RUN npm run build

FROM nginx:1.29-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
