# syntax=docker/dockerfile:1.7
# Target platform: linux/amd64 (Azure Container Apps Consumption)
# Build example: docker buildx build --platform linux/amd64 -t nova-agent-workload:m26 .

# Pinned linux/amd64 manifest for python:3.12.16-slim-trixie (Debian trixie-slim).
# Verified via `docker buildx imagetools inspect` (linux/amd64 digest unchanged on Hub as of M27C.1c).
# Debian DSA-6693-1 (CVE-2026-136270) glibc uplift is applied via trixie-security apt in build stages until
# docker-library/python rebases onto a newer debian:trixie-slim snapshot.
ARG PYTHON_BASE_IMAGE=docker.io/library/python:3.12-slim-trixie@sha256:4a68d3169325c47e1bafbb86425220f03fbdff6f079a419e8d39407183288217

FROM ${PYTHON_BASE_IMAGE} AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN apt-get update \
    && apt-get -y dist-upgrade --no-install-recommends \
    && apt-get install -y --no-install-recommends libc6 libc-bin \
    && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*

COPY integration/requirements-mcp.txt integration/requirements-mcp.txt
COPY multi_agent/requirements-a2a.txt multi_agent/requirements-a2a.txt

RUN pip install --upgrade pip \
    && pip wheel --wheel-dir /wheels \
       -r integration/requirements-mcp.txt \
       -r multi_agent/requirements-a2a.txt

COPY . /src

FROM ${PYTHON_BASE_IMAGE} AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    NOVA_RUNTIME_MODE=cloud \
    PORT=8080 \
    NOVA_BIND_ALL=1 \
    NOVA_DATA_DIR=/var/nova/data \
    NOVA_TMP_DIR=/var/nova/tmp

RUN apt-get update \
    && apt-get -y dist-upgrade --no-install-recommends \
    && apt-get install -y --no-install-recommends libc6 libc-bin ca-certificates \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* \
    && groupadd --gid 10001 nova \
    && useradd --uid 10001 --gid nova --create-home --shell /usr/sbin/nologin nova \
    && mkdir -p /app /var/nova/data /var/nova/tmp \
    && chown -R nova:nova /app /var/nova

WORKDIR /app

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* \
    && rm -rf /wheels

COPY --chown=nova:nova . /app

USER nova

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz')" || exit 1

STOPSIGNAL SIGTERM

ENTRYPOINT ["python", "-m", "container.runtime"]