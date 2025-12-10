# Stage 1: Builder - Install dependencies and build the application
FROM python:3.13-slim AS builder

# Set environment variables to prevent Python from writing pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=1.8.0 \
    POETRY_HOME="/opt/poetry" \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=1 \
    POETRY_VIRTUALENVS_CREATE=1

# Install system dependencies needed for building Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -
ENV PATH="$POETRY_HOME/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy dependency files first (for better Docker layer caching)
COPY pyproject.toml poetry.lock* ./

# Install dependencies only (no dev dependencies)
RUN poetry install --no-dev --no-root

# Copy application source code
COPY src/ ./src/
COPY scripts/ ./scripts/

# Install the application itself
RUN poetry install --no-dev

# Stage 2: Runtime - Create a smaller final image
FROM python:3.13-slim AS runtime

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Install runtime dependencies (needed for sentence-transformers and other packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Create application user (security best practice - don't run as root)
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy virtual environment from builder stage
COPY --from=builder /app/.venv /app/.venv

# Copy application code from builder
COPY --from=builder /app/src /app/src
COPY --from=builder /app/scripts /app/scripts

# Create directories for data storage
RUN mkdir -p /app/data/uploads /app/data/solutions_kb && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose the API port
EXPOSE 8000

# Health check to verify the container is working
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health', timeout=5.0)" || exit 1

# Entrypoint script that will:
# 1. Wait for Qdrant and Ollama to be ready
# 2. Pull the LLM model if needed
# 3. Index solutions from the knowledge base
# 4. Start the FastAPI application
CMD ["uvicorn", "presales_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
