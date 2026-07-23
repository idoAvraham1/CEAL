# Session service image. Build context = repo root.
#   docker build -f services/session/Dockerfile -t ceal/session .
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    SKILLS_YAML_PATH=/app/shared/skills.yaml

COPY services/session/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY services/session/app ./app
COPY services/session/prompts ./prompts
COPY services/session/fallback ./fallback

EXPOSE 8004
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004"]
