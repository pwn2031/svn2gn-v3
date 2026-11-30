"""Reusable timestamped logging utilities."""

import logging
import os
from datetime import datetime
from pathlib import Path


def get_logger(name="svn-github-migration"):
    logs_dir = Path(os.environ.get("LOGS_DIR", "logs"))
    logs_dir.mkdir(parents=True, exist_ok=True)

    log_file = logs_dir / f"{name}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.log"

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            "[%(asctime)s] %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S.%f%z",
        )

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)

        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)

        logger.addHandler(stream_handler)
        logger.addHandler(file_handler)

    return logger


def log(message):
    logger = get_logger()
    logger.info(message)