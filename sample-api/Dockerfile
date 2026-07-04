FROM python:3.10-slim

WORKDIR /app

# Install standard dependencies for FastAPI, instrumentation and system CPU monitoring
RUN pip install --no-cache-dir fastapi uvicorn prometheus-fastapi-instrumentator psutil prometheus_client

COPY app.py /app/app.py

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
