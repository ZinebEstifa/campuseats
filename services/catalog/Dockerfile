FROM python:3.12-slim

WORKDIR /srv
COPY pyproject.toml .
COPY app app
RUN pip install --no-cache-dir .

# Set PORT to the port listed for this service in CLAUDE.md.
ENV PORT=8002
EXPOSE 8002
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
