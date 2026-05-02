FROM python:3.11-slim

# Install espeak-ng for offline TTS
RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" python-multipart pydantic gTTS

# Copy app source
COPY app.py welsh_config.py ./
COPY static/ ./static/

# Runtime directories (voices/audio are mounted as volumes)
RUN mkdir -p static/audio uploads voices

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
