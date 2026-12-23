FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==20.1.0 werkzeug==2.2.2
COPY . .
CMD ["gunicorn", "app:app"]
