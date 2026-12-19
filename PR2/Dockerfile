FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.3 'psycopg[binary]==3.2.9' pika==1.3.2
WORKDIR /app
ENV PYTHONUNBUFFERED=1
