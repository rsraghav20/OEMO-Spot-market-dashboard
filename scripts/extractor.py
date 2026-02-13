from pathlib import Path
import logging

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

def extract_data():
    """
    Hybrid extraction placeholder.
    Validates raw data presence and is ready for Selenium-based extraction.
    """

    logging.info("Starting data extraction step")

    files = list(RAW_DIR.glob("*.xlsx"))

    if not files:
        logging.warning("No raw Excel files found in data/raw/")
    else:
        logging.info(f"Found {len(files)} raw Excel files")

    return files
