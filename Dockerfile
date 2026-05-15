FROM python:3.11-slim

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY scanner.py .

# Strong permission setup for output folder
RUN mkdir -p /app/output && \
    chown -R appuser:appuser /app && \
    chmod -R 777 /app/output

USER appuser

CMD ["python", "scanner.py"]
