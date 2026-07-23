# Guardrails service image.
# Build context is the REPO ROOT so we can copy the shared/ contracts in.
#   docker build -f services/guardrails/Dockerfile -t ceal/guardrails .
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    SKILLS_YAML_PATH=/app/shared/skills.yaml

COPY services/guardrails/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Frozen contracts + skills taxonomy (single source of truth).
COPY shared/ ./shared/
# Service code.
COPY services/guardrails/app ./app

EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
