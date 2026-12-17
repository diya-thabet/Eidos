"""How the server and the worker write their logs."""

from __future__ import annotations

import logging


def configure_logging(edition: str) -> None:
    """Set up logging: JSON in client mode, text in internal mode."""
    if edition == "client":
        try:
            from pythonjsonlogger.json import JsonFormatter

            handler = logging.StreamHandler()
            handler.setFormatter(
                JsonFormatter(
                    fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
                    rename_fields={"asctime": "timestamp", "levelname": "level"},
                )
            )
            logging.root.handlers = [handler]
            logging.root.setLevel(logging.INFO)
        except ImportError:
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s %(name)s %(levelname)s %(message)s",
            )
    else:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(name)s %(levelname)s %(message)s",
        )
