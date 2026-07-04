FROM python:3.10

WORKDIR /app

# Install dependencies. The standard python image includes compiler tools, ensuring chromadb compiles correctly
RUN pip install --no-cache-dir fastapi uvicorn chromadb google-generativeai pydantic requests docker

COPY main.py /app/main.py
COPY memory.py /app/memory.py
COPY reasoning.py /app/reasoning.py
COPY remediation.py /app/remediation.py
COPY seed_incidents.py /app/seed_incidents.py

EXPOSE 9000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
