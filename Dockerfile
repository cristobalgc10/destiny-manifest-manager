FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml /app/
COPY manifest_manager /app/manifest_manager
COPY admin_portal /app/admin_portal
COPY manage.py /app/manage.py
RUN pip install --no-cache-dir .

ENV PYTHONUNBUFFERED=1 DATA_DIR=/data
ENTRYPOINT ["manifest-manager"]
CMD ["run"]
