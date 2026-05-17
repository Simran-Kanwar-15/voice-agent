"""
Logger Configuration Module

Responsibility:
Initializes the Python logging framework using a dual-output pattern.
This allows logs to be simultaneously streamed to the terminal for real-time
monitoring and persisted to a log file for post-execution auditing.

Inputs:
- Settings from config.py (LOG_LEVEL)
- name: The name of the logger instance
- log_file: Path to the file where logs will be saved

Outputs:
- A configured logging.Logger instance.
"""

import logging
import os
import config

def setup_logger(name: str, log_file: str) -> logging.Logger:
    """
    Creates and configures a logger with both Stream and File handlers.
    
    Args:
        name (str): The name of the logger.
        log_file (str): The path to the destination log file.
        
    Returns:
        logging.Logger: The configured logger object.
    """
    # Ensure the directory for the log file exists
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Initialize logger
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times if logger is already configured
    if not logger.handlers:
        # Set base log level from config
        level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
        logger.setLevel(level)

        # Define common format
        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] %(message)s", 
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # Console Handler (Stream)
        sh = logging.StreamHandler()
        sh.setFormatter(formatter)
        logger.addHandler(sh)

        # File Handler (Persistent)
        # Using encoding utf-8 to handle potential special characters in scraped text logs
        fh = logging.FileHandler(log_file, encoding='utf-8')
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger