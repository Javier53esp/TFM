FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UPLOAD_DIR=/data/uploads \
    FASTEMBED_CACHE_PATH=/models

WORKDIR /app/backend

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app

# Sin permisos de administrador dentro del contenedor.
RUN useradd --system --create-home app \
    && mkdir -p /data/uploads /models \
    && chown -R app:app /data /models
USER app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
