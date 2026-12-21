FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PROFILE=private STATE_DB=/state/lab.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 -m lab && mkdir /state && chown lab /state
COPY projects projects
COPY web web
COPY server.py catalog.py extract.py backup.py ./
USER lab
EXPOSE 8000
VOLUME ["/state"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz',timeout=3).read()"
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8000","--no-proxy-headers","--no-access-log"]
