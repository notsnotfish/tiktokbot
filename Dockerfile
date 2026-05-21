FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY app/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./

RUN useradd -r -u 1000 -m botuser && chown -R botuser:botuser /app
USER botuser

CMD ["python", "bot.py"]
