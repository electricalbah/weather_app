FROM python:3.13-slim

WORKDIR /app

RUN pip install --no-cache-dir requests

COPY kawasaki_weather_tracker.py .

ENTRYPOINT ["python", "kawasaki_weather_tracker.py"]
