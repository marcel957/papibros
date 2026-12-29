# syntax=docker/dockerfile:1

# --- Build stage: pasang dependensi runtime ke virtualenv terpisah ---
FROM python:3.12.8-slim-bookworm AS build

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Manifest di-bind-mount supaya layer install cukup invalid saat requirements berubah.
# Cache pip ada di cache mount BuildKit, bukan di layer image (DL3042 false positive).
# hadolint ignore=DL3042
RUN --mount=type=bind,source=requirements.txt,target=requirements.txt \
    --mount=type=cache,target=/root/.cache/pip \
    pip install --requirement requirements.txt

# --- Runtime stage: hanya venv + kode aplikasi, jalan sebagai non-root ---
FROM python:3.12.8-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN groupadd --system --gid 1001 appgroup && \
    useradd --system --uid 1001 --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser

COPY --from=build /opt/venv /opt/venv
COPY --chown=1001:1001 app ./app

USER 1001:1001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

LABEL org.opencontainers.image.title="papibros-api" \
      org.opencontainers.image.description="Backend FastAPI Papibros" \
      org.opencontainers.image.source="https://github.com/marcel957/papibros"

ENTRYPOINT ["python", "-m", "uvicorn"]
CMD ["app.main:app", "--host", "0.0.0.0", "--port", "8000"]
