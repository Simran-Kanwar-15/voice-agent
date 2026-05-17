"""
Utility Functions Module

Responsibility:
Provides a set of reusable helper functions for text processing, data persistence,
and record management. It acts as the "Swiss Army Knife" for other modules,
handling low-level tasks like cleaning HTML text and deduplicating result sets.

Inputs:
- Various data types (strings, lists of dicts) depending on the helper.

Outputs:
- Processed data ready for higher-level logic or export.
"""

import os
import json
import re
from datetime import datetime
import config
from logger_setup import setup_logger

# Initialize a logger for utility-related operations
logger = setup_logger("Utils", config.LOG_FILE)

def create_output_folder() -> str:
    """
    Ensures the project's output directory exists.
    
    Returns:
        str: The path to the output folder.
    """
    if not os.path.exists(config.OUTPUT_FOLDER):
        os.makedirs(config.OUTPUT_FOLDER)
        logger.info(f"Created output folder: {config.OUTPUT_FOLDER}")
    return config.OUTPUT_FOLDER

def clean_text(text: str) -> str:
    """
    Performs multi-stage cleaning on raw scraped text.
    
    Args:
        text (str): The raw string to clean.
        
    Returns:
        str: The cleaned, single-line string.
    """
    if text is None:
        return ""
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    # Replace newlines and tabs with spaces, then collapse multiple spaces to one
    text = re.sub(r'\s+', ' ', text)
    
    # Filter out non-printable characters
    text = "".join(filter(lambda x: x.isprintable(), text))
    
    return text

def save_raw_json(data: list[dict], filepath: str) -> None:
    """
    Saves a list of dictionaries to a JSON file for debugging or intermediate storage.
    
    Args:
        data (list[dict]): The data to save.
        filepath (str): Target file path.
    """
    try:
        # Ensure the directory exists before saving
        create_output_folder()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info(f"Successfully saved {len(data)} records to raw JSON: {filepath}")
    except IOError as e:
        logger.warning(f"Graceful recovery: Failed to save JSON to {filepath}. Error: {e}")

def remove_duplicate_urls(records: list[dict]) -> list[dict]:
    """
    Removes duplicate records from a list based on a case-insensitive URL check.
    Preserves the original order of the first occurrence.
    
    Args:
        records (list[dict]): The list of scraped result dictionaries.
        
    Returns:
        list[dict]: A deduplicated list of records.
    """
    seen_urls = set()
    unique_records = []
    
    for record in records:
        url = record.get("url", "").lower().strip()
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_records.append(record)
    
    removed_count = len(records) - len(unique_records)
    if removed_count > 0:
        logger.info(f"Deduplication complete: Removed {removed_count} duplicate URLs.")
        
    return unique_records

def get_timestamped_filename(base: str, ext: str) -> str:
    """
    Generates a filename with the current date.
    
    Args:
        base (str): The base name of the file (e.g., "ai_research").
        ext (str): File extension without the dot (e.g., "xlsx").
        
    Returns:
        str: Formatted filename (e.g., "ai_research_2026-05-16.xlsx").
    """
    date_stamp = datetime.now().strftime("%Y-%m-%d")
    return f"{base}_{date_stamp}.{ext}"

def detect_category(text: str) -> str:
    """
    Analyzes text against keyword lists to determine the best category match.
    
    Args:
        text (str): Content or title text to analyze.
        
    Returns:
        str: The name of the matching category or 'General AI' as fallback.
    """
    if not text:
        return "General AI"
        
    text_lower = text.lower()
    
    # Iterate through keyword groups in config
    for category, keywords in config.CATEGORY_KEYWORDS.items():
        if any(kw.lower() in text_lower for kw in keywords):
            return category
            
    return "General AI"