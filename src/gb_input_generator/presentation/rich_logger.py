"""
Module for rich logging in GB Input Generator.
"""


import os
import re
from typing import Optional

from rich.console import Console


class RichLogger:
    """
    Class for logging with rich output.
    """

    def __init__(self, console: Console, debug_log_path: Optional[str] = None):
        self.console = console
        self.debug_log_path = debug_log_path
        if debug_log_path:
            try:
                os.makedirs(os.path.dirname(debug_log_path), exist_ok = True)
                with open(debug_log_path, "w", encoding = "utf-8") as f:
                    f.write("--- GB Input Generator Log Starts ---")
            except Exception:
                pass
        
    def info(self, message: str) -> None:
        self.console.print(f"[bold blue]INFO: [/bold blue] {message}.")
        self._write_debug(f"INFO: {message}.")
    
    def warning(self, message: str) -> None:
        self.console.print(f"[bold yellow]WARN: [/bold yellow] {message}.")
        self._write_debug(f"WARN: {message}.")
    
    def error(self, message: str) -> None:
        self.console.print(f"[bold red]ERROR: [/bold red] {message}.")
        self._write_debug(f"ERROR: {message}.")

    def _write_debug(self, message: str) -> None:
        if self.debug_log_path:
            clean_message = re.sub(r"\[.*?\]", "", message)
            try:
                with open(self.debug_log_path, "a", encoding = "utf-8") as f:
                    f.write(clean_message + "\n")
            except Exception:
                pass
