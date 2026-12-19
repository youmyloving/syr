FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
COPY vendor/ vendor/
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 shop && mkdir -p /var/data/syromania && chown -R shop:shop /var/data
COPY domain.py server.py production.py catalog.json ./
COPY public/ public/
ENV APP_MODE=telegram DATA_DIR=/var/data/syromania HOST=0.0.0.0 PORT=8787 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER shop
EXPOSE 8787
CMD ["python", "production.py"]
