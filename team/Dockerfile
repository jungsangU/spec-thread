# Build with the Team folder as context.
FROM node:22-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml ./
COPY specthread_team/ ./specthread_team/
COPY --from=frontend /build/specthread_team/static/ ./specthread_team/static/
RUN pip install --no-cache-dir . && useradd --system --uid 10001 team && mkdir /data && chown team /data
USER team
VOLUME ["/data"]
EXPOSE 8443
ENTRYPOINT ["specthread-team", "--database", "/data/team.sqlite"]
CMD ["serve", "--host", "0.0.0.0", "--cert", "/data/tls/cert.pem", "--key", "/data/tls/key.pem"]
