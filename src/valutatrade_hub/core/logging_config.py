import logging
import os
from logging.handlers import RotatingFileHandler

from .settings import SettingsLoader


def setup_logging() -> None:
    settings = SettingsLoader()

    log_dir = os.path.dirname(settings.get("log_file", "logs/actions.log"))
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    logger = logging.getLogger("valutatrade")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    file_handler = RotatingFileHandler(
        settings.get("log_file", "logs/actions.log"),
        maxBytes=settings.get("log_max_size_mb", 10) * 1024 * 1024,
        backupCount=settings.get("log_backup_count", 5),
    )
    file_handler.setLevel(getattr(logging, settings.get("log_level", "INFO")))
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)