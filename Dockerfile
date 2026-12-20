# syntax=docker/dockerfile:1.7
# Ferrium Blueprint — immagine multi-stage per il portale documentale statico.
# Build:  docker build -t ferrium-blueprint:local .
# Run:    docker run --rm -p 8080:8080 ferrium-blueprint:local
# Runtime: nginx-unprivileged (UID 101), porta 8080, rootfs compatibile con read-only.

ARG PYTHON_IMAGE=python:3.12-alpine
ARG NGINX_IMAGE=nginxinc/nginx-unprivileged:1.27-alpine

# ----------------------------------------------------------------- Builder stage
FROM ${PYTHON_IMAGE} AS builder

ARG PORTAL_REVISION=local

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

# Dipendenze minime: solo il convertitore Markdown (Pillow è opzionale e non serve in build).
RUN pip install --no-cache-dir "markdown==3.10.1"

# Il contesto include documenti, diagrammi, ADR, policy, template, asset del sito e script.
COPY . .

# --strict fa fallire la build se restano link interni non risolti.
# I test verificano gli artefatti critici del portale prima di passare allo stage runtime.
RUN python scripts/build_site.py --output /out/dist --strict \
    && test -s /out/dist/index.html \
    && test -s /out/dist/search-index.json \
    && test -s /out/dist/diagrams/archimate-model.png \
    && test -s /out/dist/assets/vendor/mermaid.min.js \
    && test -s /out/dist/assets/app.js \
    && test -s /out/dist/assets/styles.css

# ---------------------------------------------------------------- Runtime stage
FROM ${NGINX_IMAGE} AS runtime

ARG PORTAL_REVISION=local
ARG BUILD_DATE=1970-01-01T00:00:00Z

LABEL org.opencontainers.image.title="Ferrium Blueprint Portal" \
      org.opencontainers.image.description="Strategic Modernization & AI Governance Blueprint — portale documentale statico (scenario illustrativo)" \
      org.opencontainers.image.source="https://github.com/D-K-oss/Ferrium" \
      org.opencontainers.image.url="https://github.com/D-K-oss/Ferrium" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.revision="${PORTAL_REVISION}" \
      org.opencontainers.image.created="${BUILD_DATE}"

# Configurazione hardened: security header, CSP, gzip, /healthz, cache asset.
COPY --chown=101:101 nginx/default.conf /etc/nginx/conf.d/default.conf

# Sito statico generato: file leggibili da UID 101 (e da UID arbitrari in OpenShift).
COPY --from=builder --chown=101:101 /out/dist /usr/share/nginx/html

# UID/GID non privilegiati standard dell'immagine nginx-unprivileged.
USER 101

EXPOSE 8080

STOPSIGNAL SIGQUIT

# busybox wget è incluso nell'immagine alpine: nessuna dipendenza aggiuntiva.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
