# core/engine_logger.py

import sys
import logging
from pathlib import Path


def setup_engine_logger():
    logger = logging.getLogger("engine")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    # 🔥 FORCE logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    LOG_FILE = log_dir / "engine_runtime.log"

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler
    file_handler = logging.FileHandler(
        LOG_FILE,
        mode="a",
        encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    print("ENGINE LOG PATH:", LOG_FILE.resolve())

    return logger
