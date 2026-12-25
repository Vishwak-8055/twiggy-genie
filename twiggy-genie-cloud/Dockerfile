FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TWIGGY_DB=/data/twiggy.sqlite3 PORT=8000
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 twiggy && mkdir -p /data && chown twiggy:twiggy /data
COPY --chown=twiggy:twiggy twiggy/ ./twiggy/
COPY --chown=twiggy:twiggy scripts/ ./scripts/
COPY --chown=twiggy:twiggy web/ ./web/
COPY --chown=twiggy:twiggy data/ ./data/
USER twiggy
RUN python -m scripts.fetch_dataset
EXPOSE 8000
CMD ["python","-m","scripts.deploy"]
