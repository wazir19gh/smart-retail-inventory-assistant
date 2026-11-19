from pathlib import Path
ROOT = Path(__file__).resolve().parent
RAW_M5_DIR = ROOT / "data/raw/m5"
PROCESSED_DIR = ROOT / "data/processed"
EDA_OUTPUT_DIR = ROOT / "outputs/eda"
SALES_FILE = "sales_train_validation.csv"
CALENDAR_FILE = "calendar.csv"
PRICES_FILE = "sell_prices.csv"
SELECTED_STORES = ["CA_1"]
MAX_ITEMS_PER_STORE = 100  # Set None for all items in selected stores
TOP_N_ITEMS_FOR_PLOTS = 10
for p in (PROCESSED_DIR, EDA_OUTPUT_DIR):
    p.mkdir(parents=True, exist_ok=True)
