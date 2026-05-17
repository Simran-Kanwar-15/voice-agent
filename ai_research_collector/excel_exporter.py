"""
Excel Exporter Module

Responsibility:
Handles the generation of highly-formatted Excel reports. Unlike standard CSV 
exports, this module uses openpyxl directly to provide professional styling, 
interactive elements (hyperlinks), and data visualization (summary stats).

Direct openpyxl Approach Rationale:
Using openpyxl allows for granular control over cell borders, row heights, 
background colors, and hyperlink embedding that standard pandas .to_excel() 
wrappers often abstract away or complicate.

Sheet Structure:
1. Summary: Provides high-level KPIs of the research session and a 
   category distribution breakdown.
2. Research Data: The main grid containing all scraped metadata with 
   alternating row colors and wrap-text formatting.
"""

import os
import logging
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import config
import logger_setup
import utils

# Initialize module-level logger
logger = logger_setup.setup_logger("ExcelExporter", config.LOG_FILE)

# --- Style Constants ---
HEADER_FILL = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
ALT_ROW_FILL = PatternFill(start_color="EBF0FA", end_color="EBF0FA", fill_type="solid")
WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
THIN_SIDE = Side(border_style="thin", color="000000")
BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
WRAP_ALIGNMENT = Alignment(wrap_text=True, vertical="top")
CENTER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
LINK_FONT = Font(color="0000FF", underline="single")

def style_header_row(ws, headers: list[str]) -> None:
    """Writes and styles the top header row."""
    for col_num, header_title in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header_title)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER_ALIGNMENT
        cell.border = BORDER
    ws.row_dimensions[1].height = 30

def style_data_rows(ws, total_rows: int, total_cols: int) -> None:
    """Applies alternating colors, borders, and height to data rows."""
    for row_num in range(2, total_rows + 2):
        # Determine background fill (alternate every row)
        row_fill = ALT_ROW_FILL if row_num % 2 == 1 else WHITE_FILL
        ws.row_dimensions[row_num].height = 60  # Fixed height for visual consistency
        
        for col_num in range(1, total_cols + 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.fill = row_fill
            cell.border = BORDER
            cell.alignment = WRAP_ALIGNMENT

def auto_adjust_columns(ws) -> None:
    """Calculates and sets column widths based on cell content length."""
    for col in ws.columns:
        max_length = 0
        column_letter = col[0].column_letter
        
        for cell in col:
            try:
                if cell.value:
                    length = len(str(cell.value))
                    if length > max_length:
                        max_length = length
            except:
                pass
        
        # Apply logic: min width 12, max width 60
        adjusted_width = min(max_length + 4, 60)
        ws.column_dimensions[column_letter].width = max(adjusted_width, 12)

def create_data_sheet(wb, records: list[dict]) -> None:
    """Builds and styles the main 'Research Data' worksheet."""
    ws = wb.create_sheet("Research Data")
    headers = config.EXCEL_COLUMNS
    
    # 1. Write Header
    style_header_row(ws, headers)
    
    # 2. Write Data
    for row_idx, record in enumerate(records, 2):
        for col_idx, header in enumerate(headers, 1):
            value = record.get(header, "")
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            
            # Make URL column interactive
            if header == "URL" and value:
                cell.hyperlink = value
                cell.font = LINK_FONT
                
    # 3. Apply styles
    style_data_rows(ws, len(records), len(headers))
    auto_adjust_columns(ws)
    
    # 4. Professional UX Enhancements
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

def create_summary_sheet(wb, records: list[dict], query: str) -> None:
    """Builds the 'Summary' worksheet with metrics and breakdowns."""
    ws = wb.create_sheet("Summary", 0) # Insert as first sheet
    
    today = datetime.now().strftime("%Y-%m-%d")
    unique_sites = len(set(r.get("Website Name", "") for r in records if r.get("Website Name")))
    unique_categories = sorted(list(set(r.get("Category/Type", "") for r in records if r.get("Category/Type"))))
    with_pricing = len([r for r in records if r.get("Pricing or Features") and r.get("Pricing or Features") != "Not extracted"])
    
    stats = [
        ("Search Query", query),
        ("Export Date", today),
        ("Total Results", len(records)),
        ("Unique Websites", unique_sites),
        ("Categories Found", ", ".join(unique_categories)),
        ("Websites with Pricing Info", with_pricing)
    ]
    
    # Write stats with bold labels
    for i, (label, value) in enumerate(stats, 1):
        label_cell = ws.cell(row=i, column=1, value=label)
        label_cell.font = Font(bold=True)
        ws.cell(row=i, column=2, value=value)
        
    # --- Category Breakdown Table ---
    start_row = len(stats) + 3
    ws.cell(row=start_row, column=1, value="Category Breakdown").font = Font(bold=True, size=12)
    
    # Headers for breakdown
    breakdown_headers = ["Category", "Count"]
    for col_idx, h in enumerate(breakdown_headers, 1):
        cell = ws.cell(row=start_row + 1, column=col_idx, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        
    # Category aggregation logic
    cat_counts = {}
    for r in records:
        cat = r.get("Category/Type", "General AI")
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
        
    # Write breakdown rows
    current_row = start_row + 2
    for cat, count in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True):
        ws.cell(row=current_row, column=1, value=cat).border = BORDER
        ws.cell(row=current_row, column=2, value=count).border = BORDER
        current_row += 1
        
    auto_adjust_columns(ws)

def export_to_excel(records: list[dict], query: str) -> str:
    """
    Orchestrates the entire Excel export process.
    
    Args:
        records (list[dict]): Scraped data records.
        query (str): The research topic.
        
    Returns:
        str: Absolute path to the saved Excel file.
    """
    wb = openpyxl.Workbook()
    # Remove default empty sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]
        
    create_data_sheet(wb, records)
    create_summary_sheet(wb, records, query)
    
    # Generate filename and path
    filename = utils.get_timestamped_filename("research_report", "xlsx")
    filepath = os.path.join(config.OUTPUT_FOLDER, filename)
    
    # Save
    wb.save(filepath)
    logger.info(f"Excel report generated successfully at: {filepath}")
    
    return filepath

if __name__ == "__main__":
    # Test block
    test_data = [
        {"Title": "Test Tools", "Website Name": "test.com", "URL": "https://test.com", "Category/Type": "AI Tools"}
    ]
    export_to_excel(test_data, "Test Query")