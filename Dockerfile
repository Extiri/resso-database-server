FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends gosu && rm -rf /var/lib/apt/lists/*

RUN groupadd -r resso && useradd --no-log-init -r -g resso resso

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data && chown -R resso:resso /app

EXPOSE 5445

ENV HOST=0.0.0.0
ENV PORT=5445
ENV DATABASE_URL=sqlite+aiosqlite:///./data/resso.db

ENTRYPOINT ["./entrypoint.sh"]
CMD ["python", "-m", "app.main"]
