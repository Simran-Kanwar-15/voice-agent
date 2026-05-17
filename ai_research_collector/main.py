"""
Main Orchestrator Module

Responsibility:
Serves as the central command center for the AI Research Collector. It executes
the full automated pipeline: searching for a topic, scraping individual websites,
persisting raw data, and exporting a professional Excel report.

Workflow:
1. Initialize system (logs, folders, banner).
2. Gather user input (research topic).
3. Execute Search Engine (DuckDuckGo integration).
4. Execute Scraper (Deep metadata extraction).
5. Execute Excel Exporter (Formatted multi-sheet reporting).
6. Present final completion summary.
"""

import sys
import time
import logging
import os
from datetime import datetime

# Import project modules
import config
import logger_setup
import utils
import search_engine
import scraper
import excel_exporter

# Initialize the main logger
logger = logger_setup.setup_logger("main", config.LOG_FILE)

def print_banner():
    """Prints a professional ASCII banner using ANSI green colors."""
    GREEN = "\033[92m"
    RESET = "\033[0m"
    
    banner = f"""{GREEN}
   ╔══════════════════════════════════════════╗
   ║       AI RESEARCH COLLECTOR v1.0         ║
   ║   Automated Web Research & Excel Export  ║
   ╚══════════════════════════════════════════╝{RESET}
    """
    print(banner)
    print(f"Date:         {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Output Path:  {os.path.abspath(config.OUTPUT_FOLDER)}")
    print(f"Search Limit: {config.SEARCH_LIMIT} results")
    print("-" * 50)

def get_user_query() -> str:
    """Prompts the user for their research topic and ensures it's not empty."""
    while True:
        query = input("\nEnter your research topic or search query: ").strip()
        if query:
            logger.info(f"User query received: {query}")
            return query
        print("Topic cannot be empty. Please enter a valid search term.")

def run_pipeline(query: str):
    """
    Orchestrates the execution of the full research pipeline.
    
    Args:
        query (str): The user's research topic.
    """
    start_time = time.time()
    
    # Step 1: Initialization
    utils.create_output_folder()
    logger.info(f"Pipeline execution started for query: {query}")
    
    # Step 2: Search Engine Execution
    print("\n[1/4] Searching the web...")
    results = search_engine.get_search_results(query)
    
    if not results:
        logger.error("No search results were found for the given query.")
        print("Error: No results found. Please try a different query.")
        sys.exit(1)
        
    print(f"Found {len(results)} potential websites to analyze.")
    
    # Step 3: Deep Scraping Execution
    print("\n[2/4] Scraping websites...")
    records = scraper.scrape_all(results)
    
    if not records:
        logger.warning("Scraping completed but no data was successfully extracted.")
        print("Warning: Could not extract data from any websites (possibly blocked).")
    else:
        print(f"Successfully processed {len(records)} pages.")
        
    # Step 4: Data Persistence (Raw JSON)
    print("\n[3/4] Saving raw data...")
    raw_path = os.path.join(config.OUTPUT_FOLDER, "raw_data.json")
    utils.save_raw_json(records, raw_path)
    print(f"Raw JSON dump saved to {raw_path}")
    
    # Step 5: Professional Excel Export
    print("\n[4/4] Generating Excel report...")
    excel_path = excel_exporter.export_to_excel(records, query)
    print(f"Excel report generated: {excel_path}")
    
    # Step 6: Final Completion Summary
    elapsed_time = time.time() - start_time
    
    completion_block = f"""
   ╔══════════════════════════════════╗
   ║        PIPELINE COMPLETE         ║
   ╚══════════════════════════════════╝
   Query:        {query}
   Results:      {len(records)} websites processed
   Excel:        {os.path.basename(excel_path)}
   Raw JSON:     raw_data.json
   Logs:         {os.path.basename(config.LOG_FILE)}
   Time taken:   {elapsed_time:.1f} seconds
    """
    print(completion_block)
    logger.info(f"Pipeline finished successfully in {elapsed_time:.1f}s.")

if __name__ == "__main__":
    try:
        # 1. Show banner and get topic
        print_banner()
        user_query = get_user_query()
        
        # 2. Start the engine
        run_pipeline(user_query)
        
    except KeyboardInterrupt:
        print("\n\n[System] Process interrupted by user. Exiting safely...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error in main execution: {e}", exc_info=True)
        print(f"\n[Error] A fatal unexpected error occurred: {e}")
        print(f"Please check the log file for more details: {config.LOG_FILE}")
        sys.exit(1)