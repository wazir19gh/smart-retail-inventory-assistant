from config import *
from src.data_loader import load_m5_files
from src.data_preprocessor import select_m5_subset, m5_wide_to_long, aggregate_standard_sales, complete_daily_series
from src.data_validation import validate_sales_schema, print_validation_report

def main():
    sales, calendar, _ = load_m5_files(RAW_M5_DIR, SALES_FILE, CALENDAR_FILE, PRICES_FILE)
    subset = select_m5_subset(sales, SELECTED_STORES, MAX_ITEMS_PER_STORE)
    long = m5_wide_to_long(subset, calendar)
    standard = aggregate_standard_sales(long, frequency="D")
    standard = complete_daily_series(standard, fill_missing_with_zero=True)
    report = validate_sales_schema(standard)
    print_validation_report(report)
    output = PROCESSED_DIR / "sales_standardized.csv"
    standard.to_csv(output, index=False)
    print("\nSaved:", output, "Shape:", standard.shape)

if __name__ == "__main__": main()
