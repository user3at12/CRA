FROM python:3.11-slim

ENV flag = "CATF{SECRET}"
WORKDIR /app

COPY main.py pgclient.py /app/

RUN pip install --no-cache-dir Flask

EXPOSE 5000

CMD ["python", "main.py"]
