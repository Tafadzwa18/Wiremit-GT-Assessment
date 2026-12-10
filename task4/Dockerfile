# Wiremit transfers API image.
# Build context is the repository root (it needs task2 and task3):
#   docker build -f task4/Dockerfile -t wiremit-api .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencies first, so code changes don't reinstall them (layer cache).
COPY task3/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

# The fee package from Task 2: the exact code that was unit-tested.
COPY task2 /tmp/task2
RUN pip install /tmp/task2 && rm -rf /tmp/task2

COPY task3/app ./app

# Never run as root.
RUN useradd --system --uid 10001 --no-create-home wiremit
USER wiremit

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
