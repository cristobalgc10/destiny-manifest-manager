FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml /app/
COPY manifest_manager /app/manifest_manager
COPY admin_portal /app/admin_portal
COPY manage.py /app/manage.py
RUN pip install --no-cache-dir .

# Recorded with every capture (ADR-0021), e.g. the short git SHA.
ARG PROCESSOR_REVISION=
ENV PROCESSOR_REVISION=${PROCESSOR_REVISION}

ENV PYTHONUNBUFFERED=1 DATA_DIR=/data
ENTRYPOINT ["manifest-manager"]
CMD ["run"]
