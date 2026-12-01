FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

# Run unprivileged: the simulator only ever needs write access to /app.
RUN useradd --create-home --shell /usr/sbin/nologin app \
    && chown -R app:app /app
USER app

# Runs the full end-to-end demo: setup -> attack -> detect -> recover.
CMD ["python", "run_demo.py"]
