FROM python:3.13.5-slim
WORKDIR /app

RUN adduser --disabled-password --gecos '' appuser

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/

# dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --no-build
ENV PATH="/app/.venv/bin:$PATH"

USER appuser
COPY heimdallr ./heimdallr
COPY main.py ./

ARG HEIMDALLR_VERSION
ENV HEIMDALLR_VERSION=$HEIMDALLR_VERSION
ARG COMMIT_ID
ENV COMMIT_ID=$COMMIT_ID

CMD ["python", "main.py"]