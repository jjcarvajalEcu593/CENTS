"""Punto de entrada rápido para iniciar el servidor local Flask + SQLite."""

import os

os.environ.setdefault("CENTS_PORT", "8000")

from app.core.config import config
from app.main import app

if __name__ == "__main__":
    app.run(host=config.host, port=config.puerto, debug=True)
