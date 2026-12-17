FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# Non-root runtime user, created before any copies (see translation-server's Dockerfile);
# the usage-log directory the deployment's UsageLogConfig.path points into
RUN groupadd --gid 1000 app \
 && useradd --uid 1000 --gid app --home-dir /app --shell /usr/sbin/nologin app \
 && mkdir -p /var/log/mcp-knowledge \
 && chown app:app /var/log/mcp-knowledge

# Install dependencies before copying source for layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY mcp_knowledge/ ./mcp_knowledge/
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

USER app

EXPOSE 4202

CMD ["python", "-m", "mcp_knowledge.main", "--transport", "http"]
