"""
Configuration Module

Responsibility:
Loads all environment variables using python-dotenv and centralizes all constants,
paths, and configuration settings used across the AI Research Collector.

Inputs:
- Environment variables from .env file

Outputs:
- Constants accessible to all other modules (e.g., config.TIMEOUT)
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Constants
SEARCH_LIMIT = int(os.getenv("SEARCH_RESULTS_LIMIT", 10))
TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", 10))
RETRY_ATTEMPTS = int(os.getenv("RETRY_ATTEMPTS", 3))
OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER", "output")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
USER_AGENT_ROTATION = os.getenv("USER_AGENT_ROTATION", "true").lower() == "true"

# Derived paths
LOG_FILE = os.path.join(OUTPUT_FOLDER, "scraper.log")
RAW_JSON_FILE = os.path.join(OUTPUT_FOLDER, "raw_data.json")

# Excel Configuration
EXCEL_COLUMNS = [
    "Title", 
    "Website Name", 
    "Short Description", 
    "URL", 
    "Category/Type", 
    "Pricing or Features", 
    "Date Scraped"
]

# Auto-categorization rules
CATEGORY_KEYWORDS = {
    "AI Tools": ["ai", "artificial intelligence", "tool", "platform", "app"],
    "Research & Papers": ["paper", "research", "arxiv", "study", "scientific"],
    "Pricing & Plans": ["pricing", "plans", "subscription", "cost", "free tier"],
    "Tutorials & Courses": ["tutorial", "course", "learn", "guide", "how to"],
    "News & Updates": ["news", "update", "announcement", "release"],
    "Developer Tools": ["api", "sdk", "github", "documentation", "dev"]
}