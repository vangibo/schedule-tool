# ==============================================================================
# Stage 1: Builder
# Installs Python dependencies into an isolated virtual environment (/opt/venv).
# Keeping build tools in this stage keeps the final image small.
# ==============================================================================
FROM python:3.12-slim AS builder

# Prevent Python from writing .pyc files and enable unbuffered logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Create a virtual environment and install dependencies from requirements.txt
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt


# ==============================================================================
# Stage 2: Runtime
# Copies only the installed packages and application code into a clean image.
# ==============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Create a non-root user for better container security
RUN addgroup --system appgroup && \
    adduser --system --ingroup appgroup appuser

# Copy the pre-built virtual environment from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy the Django project files
COPY . .

# Collect static files (for Django Admin & WhiteNoise) during image build.
# A temporary secret key is used here only for build-time static collection.
RUN DJANGO_DEBUG=False \
    DJANGO_SECRET_KEY=build-time-collectstatic-placeholder \
    python manage.py collectstatic --noinput

# Give the non-root user ownership of the app directory
RUN chown -R appuser:appgroup /app
USER appuser

# Expose port 8000 for Gunicorn (Railway overrides this with $PORT at runtime)
EXPOSE 8000

# Run migrations + idempotent schedule import, then start Gunicorn bound to Railway's $PORT
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py import_nov30_schedule && gunicorn SchedulerTool.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 3"]
