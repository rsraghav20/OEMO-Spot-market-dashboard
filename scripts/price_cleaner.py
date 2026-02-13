from pathlib import Path
import pandas as pd
import pyarrow as pa
from deltalake import write_deltalake


def clean_price_dataset(
    raw_file: str,
    market_type: str,
    output_path: str,
):
    """
    Cleans OEMO price Excel files and stores them as a Delta table.

    Parameters
    ----------
    raw_file : str
        Path to raw Excel file (data/raw/*.xlsx)
    market_type : str
        Dataset name (e.g. 'Ex-Ante Aggregate Pool Price')
    output_path : str
        Delta table output directory
    """

    raw_file = Path(raw_file)
    output_path = Path(output_path)

    print(f"🧹 Cleaning file: {raw_file.name}")

    # --------------------------------------------------
    # 1. Load raw Excel (NO header assumptions)
    # --------------------------------------------------
    df = pd.read_excel(raw_file, header=None)

    # --------------------------------------------------
    # 2. Detect header row (contains 'Value' or 'Trading')
    # --------------------------------------------------
    header_row = None
    for i in range(len(df)):
        row_text = " ".join(df.iloc[i].astype(str))
        if "Value" in row_text and "Trading" in row_text:
            header_row = i
            break

    if header_row is None:
        raise ValueError("❌ Could not detect header row")

    df.columns = df.iloc[header_row]
    df = df.iloc[header_row + 1 :].reset_index(drop=True)

    # --------------------------------------------------
    # 3. Rename columns safely
    # --------------------------------------------------
    df = df.rename(
        columns={
            "Value": "Price_OMR_MWh",
            "Trading Period": "Trading_Period",
            "Interval": "Interval",
        }
    )

    # Drop empty rows
    df = df.dropna(subset=["Price_OMR_MWh"])

    # --------------------------------------------------
    # 4. Build Timestamp column
    #    Interval format: "01/11/2025 - 02/11/2025"
    #    Trading_Period: "00.30", "01.00", etc.
    # --------------------------------------------------
    df["Start_Date"] = df["Interval"].str.split("-").str[0].str.strip()
    df["Hour"] = df["Trading_Period"].str.replace(".", ":", regex=False)

    df["Timestamp"] = pd.to_datetime(
        df["Start_Date"] + " " + df["Hour"],
        format="%d/%m/%Y %H:%M",
        errors="coerce",
    )

    # --------------------------------------------------
    # 5. Final clean dataframe
    # --------------------------------------------------
    df_final = df[
        ["Timestamp", "Price_OMR_MWh"]
    ].copy()

    df_final["Price_OMR_MWh"] = pd.to_numeric(
        df_final["Price_OMR_MWh"], errors="coerce"
    )

    df_final["Market_Type"] = market_type

    # Drop bad timestamps
    df_final = df_final.dropna(subset=["Timestamp"])

    # Sort for consistency
    df_final = df_final.sort_values("Timestamp")

    # --------------------------------------------------
    # 6. Write to Delta Lake
    # --------------------------------------------------
    output_path.mkdir(parents=True, exist_ok=True)

    arrow_table = pa.Table.from_pandas(
        df_final, preserve_index=False
    )

    write_deltalake(
        str(output_path),
        arrow_table,
        mode="overwrite",
    )

    print(f"✅ Cleaned data stored at: {output_path}")
