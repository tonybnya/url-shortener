"""
Script Name : app_logging.py
Description : Stdout logging setup (LOG_LEVEL env, plain-text lines)
Author      : @tonybnya
"""

import logging
import os
import sys


def setup_logging(level: str | None = None) -> None:
    requested = (level if level is not None else os.getenv("LOG_LEVEL", "INFO")).strip()
    numeric = logging.getLevelNamesMapping().get(requested.upper())
    invalid = numeric is None
    if invalid:
        numeric = logging.INFO

    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, "_shortli", False):
            root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler._shortli = True  # type: ignore[attr-defined]
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z",
        )
    )
    root.addHandler(handler)
    root.setLevel(numeric)
    # Request middleware replaces uvicorn access logs, which include the
    # raw query string.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    if invalid:
        logging.getLogger(__name__).warning(
            "Invalid LOG_LEVEL %r, falling back to INFO", requested
        )
