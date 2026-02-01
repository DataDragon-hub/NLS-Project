FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    espeak \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip

RUN pip install torch torchvision torchaudio \
    --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app/src
ENV DOCKER_MODE=1

# CMD ["python", "-m", "assistant.app.main"]

CMD ["uvicorn", "assistant.web.server:app", "--host", "0.0.0.0", "--port", "8000"]
