FROM python:3.12-slim
WORKDIR /app
COPY server.py index.html admin.html ./
CMD ["python", "server.py"]
