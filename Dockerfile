# Универсальный образ для любого микросервиса EduSpace.
# Номер сервиса задаётся аргументом сборки, поэтому шесть контейнеров
# собираются из одного Dockerfile и отличаются только командой запуска.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1. Зависимости отдельным слоем: пересобираются только при изменении
#    requirements.txt, а не при каждой правке кода.
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r /app/requirements.txt

# 2. Исходный код и шаблоны
COPY services /app/services
COPY run_scenario.py pytest.ini /app/

# 3. Непривилегированный пользователь: контейнер не работает от root
RUN useradd --create-home --uid 10001 eduspace \
 && mkdir -p /data && chown -R eduspace:eduspace /app /data
USER eduspace

# 4. Файлы SQLite выносятся в том /data
ENV DATABASE_DIR=/data

ARG SERVICE=course
ARG PORT=8002
ENV SERVICE=${SERVICE} PORT=${PORT}
EXPOSE ${PORT}

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/openapi.json', timeout=2)"

CMD ["sh", "-c", "python -m uvicorn services.${SERVICE}_service.main:app --host 0.0.0.0 --port ${PORT}"]
