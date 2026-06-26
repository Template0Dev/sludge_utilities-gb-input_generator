"""
Module for rich logging in GB Input Generator.
Presentation layer.
"""

from datetime import datetime
import os
import re
from typing import Optional
from rich.console import Console


class RichLogger:
    """Class for logging to console with Rich formatting and to a timestamped file."""

    def __init__(self, console: Console, debug_log_path: Optional[str] = None):
        self.console = console

        if not debug_log_path:
            # Generate default timestamped file under logs/
            os.makedirs("logs", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.debug_log_path = f"logs/app_{timestamp}.log"
        else:
            self.debug_log_path = debug_log_path

        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.debug_log_path)), exist_ok=True)
            with open(self.debug_log_path, "w", encoding="utf-8") as f:
                f.write(f"--- GB Input Generator Log Starts at {datetime.now().isoformat()} ---\n")
        except Exception:
            pass

    def info(self, message: str) -> None:
        """Log info message to rich console and log file."""
        self.console.print(f"[bold blue]INFO:[/bold blue] {message}")
        self._write_debug(f"INFO: {message}")

    def warning(self, message: str) -> None:
        """Log warning message to rich console and log file."""
        self.console.print(f"[bold yellow]WARN:[/bold yellow] {message}")
        self._write_debug(f"WARN: {message}")

    def error(self, message: str) -> None:
        """Log error message to rich console and log file."""
        self.console.print(f"[bold red]ERROR:[/bold red] {message}")
        self._write_debug(f"ERROR: {message}")

    def _write_debug(self, message: str) -> None:
        """Strip rich tag markup and append message to log file."""
        if self.debug_log_path:
            # Strip rich color/markup tags (like [bold red], [/bold red], etc.)
            clean_message = re.sub(r"\[.*?\]", "", message)
            try:
                with open(self.debug_log_path, "a", encoding="utf-8") as f:
                    f.write(clean_message + "\n")
            except Exception:
                pass
