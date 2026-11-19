import pandas as pd
from config import PROCESSED_DIR, EDA_OUTPUT_DIR, TOP_N_ITEMS_FOR_PLOTS
from src.eda import run_eda

def main():
    path = PROCESSED_DIR / "sales_standardized.csv"
    if not path.exists(): raise FileNotFoundError("Run python run_day2.py first.")
    df = pd.read_csv(path, parse_dates=["date"])
    run_eda(df, EDA_OUTPUT_DIR, TOP_N_ITEMS_FOR_PLOTS)
    print("\nEDA outputs:", EDA_OUTPUT_DIR)

if __name__ == "__main__": main()
