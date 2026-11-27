FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    HF_HOME=/hf-cache \
    TRANSFORMERS_CACHE=/hf-cache \
    PIP_DEFAULT_TIMEOUT=300 \
    PIP_RETRIES=10

WORKDIR /app

COPY requirements.txt .
# CPU-only PyTorch first (~190 MB wheel) so sentence-transformers does not
# resolve the multi-GB CUDA build from PyPI.
RUN --mount=type=cache,target=/root/.cache/pip \
    for attempt in 1 2 3; do \
        pip install --prefer-binary --timeout 300 --retries 10 \
            torch==2.6.0+cpu --index-url https://download.pytorch.org/whl/cpu && exit 0; \
        echo "torch install attempt ${attempt}/3 failed; retrying..."; \
        sleep 5; \
    done; \
    exit 1
RUN --mount=type=cache,target=/root/.cache/pip \
    for attempt in 1 2 3; do \
        pip install --prefer-binary --timeout 300 --retries 10 -r requirements.txt && exit 0; \
        echo "pip install attempt ${attempt}/3 failed; retrying..."; \
        sleep 5; \
    done; \
    exit 1

COPY app ./app

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
