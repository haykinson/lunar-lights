# Lunar Lights: moon-phase Wyze bulb controller.
# Run with config.yaml mounted at /app/config.yaml (see compose.yaml).
FROM python:3.12-slim-trixie
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
ENV PYTHONUNBUFFERED=1
USER nobody
CMD ["python", "main.py"]
