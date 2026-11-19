from config import *
from src.data_loader import load_m5_files, inspect_m5_files
from src.data_preprocessor import select_m5_subset

def main():
    sales, calendar, prices = load_m5_files(RAW_M5_DIR, SALES_FILE, CALENDAR_FILE, PRICES_FILE)
    inspect_m5_files(sales, calendar, prices)
    subset = select_m5_subset(sales, SELECTED_STORES, MAX_ITEMS_PER_STORE)
    print("\nSELECTED SUBSET:", subset.shape)
    print("Stores:", subset.store_id.unique().tolist(), "Unique items:", subset.item_id.nunique())
    print("Day columns:", sum(str(c).startswith("d_") for c in subset.columns))

if __name__ == "__main__": main()
