# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Add minimal build deps for any wheel that needs compiling
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc g++ make \
    libffi-dev libssl-dev libsqlite3-dev \
    curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cache layer for Python deps
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# App code
COPY . /app

# Default envs (override via .env / compose)
ENV API_BASE=http://localhost:8000 \
    CHROMA_DIR=./.chroma \
    COLLECTION=regulations

EXPOSE 8000 8501
CMD ["/bin/bash"]
