FROM python:3.12-slim
RUN pip install --no-cache-dir PyMySQL==1.1.1 cryptography==44.0.2 "psycopg[binary]==3.2.9"
WORKDIR /app
CMD ["python","migrate.py"]
