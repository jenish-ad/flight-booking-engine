"""One place that configures logging for the whole backend.

Every module calls `logger = get_app_logger(__name__)`. The first call sets up
the root logger (console + a file rotated at midnight); later calls only return
a named logger, so handlers are never added twice.
"""

import logging
import sys
from logging.handlers import TimedRotatingFileHandler
from typing import Self

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(lineno)d | %(message)s"
LOG_FILE = "backend.log"


class LogManager:
    _instance: "LogManager | None" = None

    def __new__(cls) -> Self:
        # Singleton: every caller shares the one instance, so setup runs once.
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._configure()
        return cls._instance

    def _configure(self) -> None:
        formatter = logging.Formatter(LOG_FORMAT)

        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(formatter)

        # Keeps a week of daily files: backend.log, backend.log.2026-12-12, ...
        file_handler = TimedRotatingFileHandler(
            LOG_FILE, when="midnight", backupCount=7, encoding="utf-8", delay=True
        )
        file_handler.setFormatter(formatter)

        root = logging.getLogger()
        root.setLevel(logging.INFO)
        root.addHandler(console)
        root.addHandler(file_handler)

    def get_logger(self, name: str) -> logging.Logger:
        return logging.getLogger(name)


def get_app_logger(name: str) -> logging.Logger:
    return LogManager().get_logger(name)
