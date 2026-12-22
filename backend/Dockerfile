FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GUNICORN_WORKERS=3
WORKDIR /app
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY  --chown=appuser:appgroup . .
ENV PYTHAINLP_DATA=/app/.pythainlp-data
RUN mkdir -p /app/media /app/.pythainlp-data && chown -R appuser:appgroup /app/media /app/.pythainlp-data
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS} --timeout 60"]
