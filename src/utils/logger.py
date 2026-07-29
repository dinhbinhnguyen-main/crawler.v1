# src/utils/logger.py
import os
import logging

class ColoredFormatter(logging.Formatter):
    """Custom logging formatter to add colors to console output based on level."""
    
    COLORS = {
        logging.DEBUG: "\033[36m",    # Cyan
        logging.INFO: "\033[32m",     # Green
        logging.WARNING: "\033[33m",  # Yellow
        logging.ERROR: "\033[31m",    # Red
        logging.CRITICAL: "\033[1;31m" # Bold Red
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelno, self.RESET)
        return f"{color}{super().format(record)}{self.RESET}"

def get_logger(name: str) -> logging.Logger:
    """
    Initializes a thread-safe Logger instance.

    Args:
        name (str): The name of the logger, typically __name__.

    Returns:
        logging.Logger: Configured logger instance with console and file handlers.
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        logger.setLevel(os.getenv("LOG_LEVEL", "DEBUG"))
        
        log_format = '%(asctime)s | %(levelname)-8s | [%(threadName)s] %(name)s | %(filename)s:%(lineno)d | %(message)s'
        formatter = logging.Formatter(log_format)
        
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(ColoredFormatter(log_format))
        
        logger.addHandler(console_handler)
        
        logger.propagate = False
        
    return logger