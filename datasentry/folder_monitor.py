"""Watch folders for new datasets (milestone 2+)."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class FolderMonitor:
    """Placeholder for automatic folder monitoring."""

    def __init__(self, paths: list[Path] | None = None) -> None:
        self.paths = paths or []

    def start(self) -> None:
        logger.info("Folder monitoring is not implemented in milestone 1.")

    def stop(self) -> None:
        logger.info("Folder monitor stopped.")