import time
import shutil
import os
import subprocess
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime, timedelta

from price_cleaner import clean_price_dataset
from merge_prices import merge_all_price_tables

# ==================================================
# CONFIG
# ==================================================
OEMO_URL = "https://www.oemo.om/market-information/market-information/market-data/"
# --------------------------------------------------
# DYNAMIC DATE RANGE (TODAY → 1 YEAR BACK)
# --------------------------------------------------
TODAY = datetime.today()
ONE_YEAR_BACK = TODAY - timedelta(days=365)

FROM_DATE = ONE_YEAR_BACK.strftime("%d/%m/%Y")
TO_DATE = TODAY.strftime("%d/%m/%Y")

print(f"📅 Dynamic date range set: {FROM_DATE} → {TO_DATE}")

DOWNLOADS_DIR = Path.home() / "Downloads"
RAW_DIR = Path("data/raw")

DATASETS = {
    "Ex-Ante Aggregate Pool Price": "ex_ante_aggregate_pool_price.xlsx",
    "Ex-Ante System Marginal Price": "ex_ante_smp.xlsx",
    "Ex-Post Indicative Aggregate Pool Price": "ex_post_indicative_aggregate_pool_price.xlsx",
    "Ex-Post Confirmed Aggregate Pool Price": "ex_post_confirmed_aggregate_pool_price.xlsx",
    "Ex-Post Indicative System Marginal Price": "ex_post_indicative_smp.xlsx",
    "Ex-Post Confirmed System Marginal Price": "ex_post_confirmed_smp.xlsx",
}

# ==================================================
# WINDOWS-SAFE RESET
# ==================================================
def _force_delete(func, path, exc_info):
    try:
        os.chmod(path, 0o777)
        func(path)
    except Exception:
        pass


def reset_data_directories():
    paths = [
        Path("data/raw"),
        Path("data/cleaned/prices"),
        Path("data/cleaned/prices_all"),
    ]

    for p in paths:
        if p.exists():
            shutil.rmtree(p, onerror=_force_delete)
            time.sleep(1)
        p.mkdir(parents=True, exist_ok=True)

    print("🧹 Old data deleted. Fresh run started.\n")

# ==================================================
# BROWSER
# ==================================================
def open_browser():
    options = Options()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )
    driver.get(OEMO_URL)
    return driver

# ==================================================
# OEMO ACTIONS
# ==================================================
def select_dataset(driver, name):
    wait = WebDriverWait(driver, 40)
    el = wait.until(
        EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(),'{name}')]"))
    )
    driver.execute_script("arguments[0].scrollIntoView(true);", el)
    el.click()
    print(f"✅ Dataset selected: {name}")


def set_dates(driver):
    wait = WebDriverWait(driver, 40)

    from_input = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//*[contains(text(),'From')]/following::input[1]")
        )
    )
    to_input = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//*[contains(text(),'To')]/following::input[1]")
        )
    )

    driver.execute_script(
        "arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'));",
        from_input,
        FROM_DATE,
    )
    driver.execute_script(
        "arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'));",
        to_input,
        TO_DATE,
    )

    print(f"📅 Dates set: {FROM_DATE} → {TO_DATE}")


def wait_for_auto_search_and_data_load(driver):
    wait = WebDriverWait(driver, 120)
    wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//table | //div[contains(@class,'table')]")
        )
    )
    print("📊 Data loaded (auto-search completed)")
    time.sleep(3)


def verify_dataset_loaded(driver, expected):
    page_text = driver.find_element(By.TAG_NAME, "body").text
    if expected not in page_text:
        raise RuntimeError(f"❌ Wrong dataset loaded: {expected}")
    print(f"🔎 Verified dataset: {expected}")


def click_excel(driver):
    wait = WebDriverWait(driver, 40)
    excel = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//*[contains(text(),'Excel')]"))
    )
    excel.click()
    print("⬇ Excel clicked")

# ==================================================
# FILE HANDLING
# ==================================================
def wait_for_download():
    start = time.time()
    while time.time() - start < 120:
        files = [
            f for f in DOWNLOADS_DIR.glob("*.xlsx")
            if not f.name.endswith(".crdownload")
        ]
        if files:
            return max(files, key=lambda f: f.stat().st_mtime)
        time.sleep(1)
    raise TimeoutError("❌ Download timeout")


def move_to_raw(src, name):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / name
    if target.exists():
        target.unlink()
    shutil.move(str(src), str(target))
    print(f"📁 Saved raw file: {target}")
    return target

# ==================================================
# MAIN PIPELINE
# ==================================================
if __name__ == "__main__":
    reset_data_directories()

    driver = open_browser()

    for dataset, filename in DATASETS.items():
        print(f"\n🚀 PROCESSING {dataset}")

        driver.get(OEMO_URL)
        time.sleep(5)

        select_dataset(driver, dataset)
        set_dates(driver)

        wait_for_auto_search_and_data_load(driver)
        verify_dataset_loaded(driver, dataset)

        click_excel(driver)

        print("⏳ Waiting for download...")
        downloaded = wait_for_download()
        raw_file = move_to_raw(downloaded, filename)

        clean_price_dataset(
            raw_file=str(raw_file),
            market_type=dataset,
            output_path=f"data/cleaned/prices/{filename.replace('.xlsx','')}",
        )

    driver.quit()

    # 🔹 MERGE ALL PRICES
    merge_all_price_tables()

    print("\n✅ PIPELINE COMPLETED SUCCESSFULLY")

    # 🔹 LAUNCH STREAMLIT
    subprocess.run(
        ["python", "-m", "streamlit", "run", "dashboard/app.py"],
        check=False,
    )
