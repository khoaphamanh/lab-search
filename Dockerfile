FROM python:3.13.18-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY app.py ./
COPY static static
COPY data data
ENV HOST=0.0.0.0 PORT=8000
EXPOSE 8000
CMD ["/app/.venv/bin/python", "app.py"]
