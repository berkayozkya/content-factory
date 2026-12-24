FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FORCE_CPU_ENCODER=1 \
    VPS_X264_PRESET=veryfast \
    VPS_X264_CRF=20

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-dejavu-core \
    fonts-noto-core \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run all 4 channels once & stage into /app/output/daily_ready/YYYY-MM-DD/
CMD ["python", "-u", "daily_factory.py", "--move", "--keep-days", "14"]
