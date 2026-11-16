FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt requirements-frontend.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-frontend.txt

COPY src ./src

ENV MEMORYAI_DB_PATH=/data/memorias.db
RUN mkdir -p /data

EXPOSE 8000 8501

# Padrão: backend. O frontend sobrescreve o comando no docker-compose.
CMD ["uvicorn", "src.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]