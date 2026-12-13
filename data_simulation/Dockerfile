FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    SIM_STATE_PATH=/app/state/sim_state.json

WORKDIR /app

COPY pyproject.toml ./
COPY sim ./sim

RUN pip install --no-cache-dir . \
    && useradd -r -u 10001 appuser \
    && mkdir -p /app/state \
    && chown -R appuser:appuser /app/state

USER appuser

ENTRYPOINT ["python", "-m", "sim"]
CMD ["--mode", "realtime"]
