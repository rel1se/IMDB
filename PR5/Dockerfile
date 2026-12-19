FROM python:3.12-slim
RUN pip install --no-cache-dir pymongo==4.11.3 "psycopg[binary]==3.2.9"
WORKDIR /app
CMD ["python","etl.py"]
