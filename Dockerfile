# Use a slim Python base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependency files
COPY pyproject.toml .

# Generate uv.lock during the build
RUN uv lock

# Install dependencies with uv
RUN uv sync --frozen

# Copy source code
COPY src/ src/

# Apply schema fixes (PR #53 + additional fixes for pydantic 2.13)
# Reference: https://github.com/QuantConnect/mcp-server/pull/53
COPY apply_pr53_fix.py .
RUN python apply_pr53_fix.py

# Run the server
CMD ["uv", "run", "src/main.py"]
