FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app app
COPY backend/scripts scripts
COPY backend/data/kb data/kb
RUN mkdir -p /data /app/uploads && chown 10001:10001 /data /app/uploads
USER 10001
ENV DATABASE_URL=sqlite:////data/booking.db PYTHONDONTWRITEBYTECODE=1
CMD ["sh","-ec","python -m scripts.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
