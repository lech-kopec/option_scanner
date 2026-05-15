FROM python:3.11-slim

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# 1. System dependencies - rarely changes
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 2. Python dependencies - this layer should be cached
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Copy code LAST (this changes often)
COPY scanner.py .
COPY dashboard.py .

# Setup output directory
RUN mkdir -p /app/output && \
    chown -R appuser:appuser /app && \
    chmod -R 777 /app/output

USER appuser

EXPOSE 8501

CMD ["python", "scanner.py"]
