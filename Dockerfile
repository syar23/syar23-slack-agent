FROM python:3.11-slim

WORKDIR /app

# Install deps first (cached layer — only rebuilds when requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY slack_bot.py .
COPY ingest.py .

# Fly.io expects a non-root user
RUN useradd -m appuser
USER appuser

CMD ["python", "slack_bot.py"]
