FROM python:3.12-slim

WORKDIR /app

COPY server.py request_test.py ./
COPY templates/ ./templates/
COPY content/ ./content/

EXPOSE 8080

CMD ["python", "server.py", "/app/content"]