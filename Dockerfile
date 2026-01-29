# Multi-stage build for SecondBrain API (Python only)

# Stage 1: Python dependencies
FROM python:3.11-slim as python-builder

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Final image
FROM python:3.11-slim

WORKDIR /app

# Copy Python dependencies
COPY --from=python-builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages

# Copy Python code
COPY app/ ./app/
COPY requirements.txt .

# Create logs directory
RUN mkdir -p logs

# Expose API port only
EXPOSE 8000

# Environment
ENV PYTHONUNBUFFERED=1
ENV PYTHON_API_PORT=8000

# Health check using httpx (which is in requirements.txt)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD python -c "import httpx; httpx.get('http://localhost:8000/health', timeout=5)" || exit 1

# Start FastAPI (bridge runs in separate service)
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
