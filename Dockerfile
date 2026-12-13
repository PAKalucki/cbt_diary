FROM ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 AS uv
FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DIARY_DATA=/data DIARY_KEYS=/keys \
    PATH="/app/.venv/bin:${PATH}"
WORKDIR /app
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project --no-build --no-python-downloads --no-cache \
    && install -d -o 10001 -g 10001 -m 0700 /data /keys
COPY config config
COPY diary diary
COPY manage.py .
COPY scripts/keys.py scripts/start.sh scripts/
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --start-interval=2s CMD ["python","-c","import http.client,os;c=http.client.HTTPConnection('127.0.0.1',8000,timeout=4);c.request('GET','/healthz',headers={'Host':os.getenv('DIARY_HOST','127.0.0.1')});assert c.getresponse().status==200"]
CMD ["/bin/sh","scripts/start.sh"]
