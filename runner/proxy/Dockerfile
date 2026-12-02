# The runner's authenticating proxy (standard library Python only: no packages to install or keep patched).
FROM python:3.12.7-slim-bookworm
RUN useradd --system --uid 10001 --no-create-home proxy
WORKDIR /app
COPY signing.py proxy.py selftest.py ./
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
EXPOSE 8080
CMD ["python", "-I", "proxy.py"]
