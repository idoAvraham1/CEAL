# RAG service image. Build context = repo root.
#   docker build -f services/rag/Dockerfile -t ceal/rag .
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    SKILLS_YAML_PATH=/app/shared/skills.yaml

COPY services/rag/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY services/rag/app ./app
COPY services/rag/corpus ./corpus

EXPOSE 8003
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
