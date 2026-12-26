FROM python:3.11-slim
WORKDIR /srv/python-backend
ENV PYTHONPATH=/srv:/srv/python-backend PYTHONUNBUFFERED=1
COPY python-backend/*.lock ./
ARG VECTOR_SEARCH=0
RUN if [ "$VECTOR_SEARCH" = 1 ]; then pip install --no-cache-dir -r optional.lock; else pip install --no-cache-dir -r requirements.lock; fi
COPY python-backend .
COPY ai /srv/ai
COPY runbooks /srv/runbooks
CMD ["sh","-c","alembic upgrade head && uvicorn app.api.main:app --host 0.0.0.0 --port 8000"]
