# AgentDR collector/control-plane image. Mirrors the broker's build shape.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1

# Install the hash-pinned runtime set first for layer caching.
COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-deps -e .

EXPOSE 8701
ENTRYPOINT ["agentdr"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8701"]
