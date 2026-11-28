FROM python:3.12-slim

WORKDIR /app
COPY scripts/telegram_bridge.py /app/telegram_bridge.py
ENV TELEGRAM_STATE_FILE=/state/telegram_state.json
VOLUME ["/state"]

CMD ["python", "/app/telegram_bridge.py"]
