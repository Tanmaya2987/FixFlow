
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN python -c "from pathlib import Path; p=Path('requirements.txt'); lines=p.read_text(encoding='utf-8').splitlines(); Path('/tmp/requirements.txt').write_text('\n'.join(line for line in lines if not line.strip().lower().startswith('pywin32=='))+'\n', encoding='utf-8')" \
    && pip install --no-cache-dir --default-timeout=300 --retries=10 -r /tmp/requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
