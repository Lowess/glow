"""Gunicorn configuration for the Glow web service."""

from os import environ

bind = f"0.0.0.0:{environ.get('GLOW_PORT', '5000')}"
workers = int(environ.get("GUNICORN_WORKERS", "1"))
preload_app = True
max_requests = 1000
accesslog = "-"
errorlog = "-"
