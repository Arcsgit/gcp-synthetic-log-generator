"""Logging configuration"""

import logging
import sys
from pathlib import Path
from typing import Optional
from logging.handlers import RotatingFileHandler


def setup_logging(
        log_level: str = "INFO",
        log_format: Optional[str] = None,
        log_to_file: bool = False,
        log_file_path: Optional[str] = None
) -> None:
    """
    Configure application logging.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Custom log format string
        log_to_file: Whether to log to file
        log_file_path: Path to log file
    """
    # Set log level
    level = getattr(logging, log_level.upper(), logging.INFO)

    # Set log format
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Create formatter
    formatter = logging.Formatter(log_format, datefmt="%Y-%m-%d %H:%M:%S")

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler (if enabled)
    if log_to_file and log_file_path:
        try:
            # Ensure directory exists
            log_dir = Path(log_file_path).parent
            log_dir.mkdir(parents=True, exist_ok=True)

            # Create rotating file handler (10MB per file, keep 5 backups)
            file_handler = RotatingFileHandler(
                log_file_path,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,
                encoding="utf-8"
            )
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)

            logging.info(f"File logging enabled: {log_file_path}")
        except Exception as e:
            logging.error(f"Failed to setup file logging: {e}")

    # Set specific loggers to less verbose
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("faker").setLevel(logging.WARNING)
    logging.getLogger("pydantic").setLevel(logging.WARNING)

    logging.info(f"Logging configured - Level: {log_level}")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(name)


# Convenience function to log with context
class ContextLogger:
    """Logger with context support"""

    def __init__(self, logger: logging.Logger, **context):
        self.logger = logger
        self.context = context

    def _format_message(self, message: str) -> str:
        """Format message with context"""
        if not self.context:
            return message

        context_str = " | ".join(f"{k}={v}" for k, v in self.context.items())
        return f"{message} [{context_str}]"

    def debug(self, message: str, **extra_context):
        """Log debug message with context"""
        full_context = {**self.context, **extra_context}
        context_logger = ContextLogger(self.logger, **full_context)
        self.logger.debug(context_logger._format_message(message))

    def info(self, message: str, **extra_context):
        """Log info message with context"""
        full_context = {**self.context, **extra_context}
        context_logger = ContextLogger(self.logger, **full_context)
        self.logger.info(context_logger._format_message(message))

    def warning(self, message: str, **extra_context):
        """Log warning message with context"""
        full_context = {**self.context, **extra_context}
        context_logger = ContextLogger(self.logger, **full_context)
        self.logger.warning(context_logger._format_message(message))

    def error(self, message: str, **extra_context):
        """Log error message with context"""
        full_context = {**self.context, **extra_context}
        context_logger = ContextLogger(self.logger, **full_context)
        self.logger.error(context_logger._format_message(message))

    def critical(self, message: str, **extra_context):
        """Log critical message with context"""
        full_context = {**self.context, **extra_context}
        context_logger = ContextLogger(self.logger, **full_context)
        self.logger.critical(context_logger._format_message(message))


def with_context(logger: logging.Logger, **context) -> ContextLogger:
    """
    Create a logger with context.

    Args:
        logger: Base logger
        **context: Context key-value pairs

    Returns:
        ContextLogger instance
    """
    return ContextLogger(logger, **context)
