FROM python:3.11-slim

WORKDIR /app

COPY services/agent/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY services/agent/ ./services/agent/

ENV PYTHONPATH=/app

CMD ["uvicorn", "services.agent.main:app", "--host", "0.0.0.0", "--port", "8080"]
