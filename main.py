import logging
from pathlib import Path

from scripts.extractor import extract_data
from scripts.price_cleaner import clean_price_dataset

logging.basicConfig(level=logging.INFO)

RAW_DIR = Path("data/raw")
CLEAN_PRICE_DIR = Path("data/cleaned/prices")

PRICE_DATASETS = [
    # ---------- Ex-Ante ----------
    {
        "raw_file": RAW_DIR / "ex_ante_aggregate_pool_price.xlsx",
        "market_type": "Ex-Ante",
        "source": "Aggregate Pool Price",
        "output": CLEAN_PRICE_DIR / "aggregate_pool_price_ex_ante",
    },
    {
        "raw_file": RAW_DIR / "ex_ante_smp.xlsx",
        "market_type": "Ex-Ante",
        "source": "System Marginal Price",
        "output": CLEAN_PRICE_DIR / "smp_ex_ante",
    },

    # ---------- Ex-Post Indicative ----------
    {
        "raw_file": RAW_DIR / "ex_post_indicative_aggregate_pool_price.xlsx",
        "market_type": "Ex-Post Indicative",
        "source": "Aggregate Pool Price",
        "output": CLEAN_PRICE_DIR / "aggregate_pool_price_ex_post_indicative",
    },
    {
        "raw_file": RAW_DIR / "ex_post_indicative_smp.xlsx",
        "market_type": "Ex-Post Indicative",
        "source": "System Marginal Price",
        "output": CLEAN_PRICE_DIR / "smp_ex_post_indicative",
    },

    # ---------- Ex-Post Confirmed ----------
    {
        "raw_file": RAW_DIR / "ex_post_confirmed_aggregate_pool_price.xlsx",
        "market_type": "Ex-Post Confirmed",
        "source": "Aggregate Pool Price",
        "output": CLEAN_PRICE_DIR / "aggregate_pool_price_ex_post_confirmed",
    },
    {
        "raw_file": RAW_DIR / "ex_post_confirmed_smp.xlsx",
        "market_type": "Ex-Post Confirmed",
        "source": "System Marginal Price",
        "output": CLEAN_PRICE_DIR / "smp_ex_post_confirmed",
    },
]


def run_pipeline():
    logging.info("🚀 Starting OEMO automation pipeline")

    # Step 1: Extraction (hybrid / validation)
    extract_data()

    # Step 2: Cleaning + Delta storage
    for ds in PRICE_DATASETS:
        if ds["raw_file"].exists():
            clean_price_dataset(
                raw_file=ds["raw_file"],
                market_type=ds["market_type"],
                source=ds["source"],
                output_path=ds["output"],  # ✅ FIXED
            )
        else:
            logging.warning(f"Missing file: {ds['raw_file'].name}")

    logging.info("✅ Pipeline execution completed")

if __name__ == "__main__":
    run_pipeline()
