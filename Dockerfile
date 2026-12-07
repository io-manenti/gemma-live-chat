# Build stage for Python app
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends wget && rm -rf /var/lib/apt/lists/*

# Download and install uv
RUN wget -qO- https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Copy project files
COPY pyproject.toml ./
# COPY uv.lock ./ # Skip copying lockfile to strictly use pyproject.toml for this fix, or copy and remove.
# Better: Just copy pyproject.toml and let uv generate lockfile.

# Install packages using uv sync (will generate lockfile)
RUN uv sync --no-dev --no-editable

# Copy source code
COPY src ./src
COPY assets ./assets
# Create necessary directories
RUN mkdir -p database


# Runtime stage using Debian slim (glibc compatible with Ubuntu binaries)
FROM python:3.12-slim AS runtime

WORKDIR /app

# Install runtime dependencies for llama-server (libgomp for OpenMP) and health check (curl)
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY --from=builder /app/src /app/src
COPY --from=builder /app/assets /app/assets
RUN mkdir -p database


# Copy llama-server binaries and model
COPY model/bin /app/model/bin
COPY model/*.gguf /app/model/

# Copy startup script
COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

# Set environment
ENV PYTHONPATH="/app/.venv/lib/python3.12/site-packages:/app/src"
ENV PATH="/app/.venv/bin:$PATH"
ENV LD_LIBRARY_PATH="/app/model/bin"

# Expose ports
EXPOSE 5001 8080

# Run startup script
CMD ["/app/start.sh"]
