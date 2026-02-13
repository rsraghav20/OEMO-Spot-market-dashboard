from pathlib import Path
import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake


# --------------------------------------------------
# CONFIG
# --------------------------------------------------
CLEANED_PRICES_DIR = Path("data/cleaned/prices")
MERGED_OUTPUT_DIR = Path("data/cleaned/prices_all")


def merge_all_price_tables():
    """
    Merges all individual price Delta tables into one unified Delta table.
    """

    print("🔄 Merging all price Delta tables...")

    dataframes = []

    # Loop through each dataset folder
    for dataset_dir in CLEANED_PRICES_DIR.iterdir():
        if not dataset_dir.is_dir():
            continue

        try:
            dt = DeltaTable(str(dataset_dir))
            df = dt.to_pandas()
            dataframes.append(df)
            print(f"  ✅ Loaded: {dataset_dir.name}")
        except Exception as e:
            print(f"  ⚠ Skipped {dataset_dir.name}: {e}")

    if not dataframes:
        raise RuntimeError("❌ No Delta tables found to merge")

    # Combine all datasets
    merged_df = pd.concat(dataframes, ignore_index=True)

    # Sort for consistency
    merged_df = merged_df.sort_values("Timestamp")

    # Write merged Delta table
    MERGED_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    arrow_table = pa.Table.from_pandas(
        merged_df, preserve_index=False
    )

    write_deltalake(
        str(MERGED_OUTPUT_DIR),
        arrow_table,
        mode="overwrite",
    )

    print(f"\n✅ Merged Delta table written to: {MERGED_OUTPUT_DIR}")


# --------------------------------------------------
# RUN
# --------------------------------------------------
if __name__ == "__main__":
    merge_all_price_tables()
