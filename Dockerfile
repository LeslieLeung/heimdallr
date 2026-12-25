FROM python:3.13.5-slim
WORKDIR /app

RUN adduser --disabled-password --gecos '' appuser

RUN pip install --no-cache-dir uv

# dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH"

USER appuser
COPY heimdallr ./heimdallr
COPY main.py ./

ARG HEIMDALLR_VERSION
ENV HEIMDALLR_VERSION=$HEIMDALLR_VERSION
ARG COMMIT_ID
ENV COMMIT_ID=$COMMIT_ID

CMD ["python", "main.py"]