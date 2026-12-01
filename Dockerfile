FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common ./common
COPY part1 ./part1
COPY part2 ./part2
COPY part3 ./part3
COPY team_config.json .
RUN mkdir /data && chown 10001:10001 /data
USER 10001:10001
ENV PROJECT_DB=/data/project.db
ENTRYPOINT ["python", "-m", "common.serve", "--host", "0.0.0.0"]
