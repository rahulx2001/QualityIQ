FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

COPY . .

ENV QUBOT_DB=/app/data/nhtsa.duckdb
ENV OPS_DB_PATH=/app/var/ops/ops.duckdb
ENV DB_PATH=/app/var/ops/pipeline.db
ENV APP_ENV=production
ENV PYTHONUNBUFFERED=1
RUN mkdir -p /app/var/ops

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]