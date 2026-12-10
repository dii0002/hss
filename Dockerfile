FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SALON_DB=/data/salon.db
WORKDIR /app
COPY requirements-backend.txt .
RUN pip install --no-cache-dir -r requirements-backend.txt && useradd --uid 10001 --create-home salon && mkdir /data && chown salon:salon /data
COPY app ./app
COPY data/catalog.json ./data/catalog.json
COPY seed.py .
USER salon
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM runtime AS tests
USER root
COPY requirements-frontend.txt requirements-test.txt ./
RUN pip install --no-cache-dir -r requirements-frontend.txt -r requirements-test.txt
COPY tests ./tests
COPY pytest.ini ui.py ./
RUN mkdir -p /app/data && chown -R salon:salon /app/data
USER salon
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
