import logging
import os
from pathlib import Path
from datetime import datetime

# ANSI Color Codes for Console Output
class LogColors:
    RESET = "\033[0m"
    INFO = "\033[94m"     # Blue
    WARNING = "\033[93m"  # Yellow
    ERROR = "\033[91m"    # Red
    SUCCESS = "\033[92m"  # Green

class ColoredFormatter(logging.Formatter):
    """Custom logging formatter to add colors to console outputs based on log level."""
    
    # Custom numeric level for SUCCESS to fit into standard logging levels
    SUCCESS_LEVEL_NUM = 25

    def format(self, record):
        log_fmt = "[%(asctime)s] [%(levelname)s] %(message)s"
        
        # Apply colors depending on the log level
        if record.levelno == logging.INFO:
            record.levelname = f"{LogColors.INFO}{record.levelname}{LogColors.RESET}"
        elif record.levelno == logging.WARNING:
            record.levelname = f"{LogColors.WARNING}{record.levelname}{LogColors.RESET}"
        elif record.levelno == logging.ERROR:
            record.levelname = f"{LogColors.ERROR}{record.levelname}{LogColors.RESET}"
        elif record.levelno == self.SUCCESS_LEVEL_NUM:
            record.levelname = f"{LogColors.SUCCESS}{record.levelname}{LogColors.RESET}"
            
        formatter = logging.Formatter(log_fmt, datefmt="%Y-%m-%d %H:%M:%S")
        return formatter.format(record)

class Logger:
    """A clean, production-grade wrapper around standard Python logging 
    supporting absolute path resolving, structured logs, and colored terminal feeds.
    """
    SUCCESS_LEVEL_NUM = 25

    def __init__(self, name: str = "AI_Framework") -> None:
        # Resolve target logging directories cleanly using Pathlib relative to package layout
        base_path = Path(__file__).resolve().parent
        log_dir = base_path / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Enforce distinct dynamic filename tokens using daily date strings
        log_file = log_dir / f"app_{datetime.now().strftime('%Y-%m-%d')}.log"

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # Clear existing handlers to prevent duplicate message pipes
        if self.logger.hasHandlers():
            self.logger.handlers.clear()

        # Add custom SUCCESS level globally to standard logging module instance
        logging.addLevelName(self.SUCCESS_LEVEL_NUM, "SUCCESS")

        # 1. Standard Persistent File Handler System (Forced UTF-8 to prevent Windows cp1252 anomalies)
        file_formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)

        # 2. Modern Colored Stream Console Handler Environment
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(ColoredFormatter())
        self.logger.addHandler(console_handler)

    def info(self, message: str) -> None:
        """Logs standard information signals to active handlers."""
        self.logger.info(message)

    def warning(self, message: str) -> None:
        """Logs defensive warning thresholds or predictive risks."""
        self.logger.warning(message)

    def error(self, message: str) -> None:
        """Logs structural runtime errors or system dependency anomalies."""
        self.logger.error(message, exc_info=True)

    def success(self, message: str) -> None:
        """Logs validated functional achievements or completed framework tasks."""
        self.logger.log(self.SUCCESS_LEVEL_NUM, message)