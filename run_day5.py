"""Day 5: refit selected model on all history and forecast the next 28 days."""
from pathlib import Path
import pandas as pd
from config import PROCESSED_DIR
from src.forecasting import generate_future_forecasts

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs' / 'forecasting'
HORIZON_DAYS = 28


def main():
    input_file = PROCESSED_DIR / 'sales_standardized.csv'
    best_file = OUT / 'best_model_by_sku.csv'
    segment_file = OUT / 'sku_demand_segmentation.csv'
    for path in (input_file, best_file, segment_file):
        if not path.exists():
            raise FileNotFoundError(f'Missing {path}. Run Day 2 and Day 4 first.')
    sales = pd.read_csv(input_file, parse_dates=['date'])
    best = pd.read_csv(best_file)
    segmentation = pd.read_csv(segment_file)
    future = generate_future_forecasts(sales, best, HORIZON_DAYS)
    future.to_csv(OUT/'future_forecasts.csv', index=False)
    keys = ['sku_id'] + (['store_id'] if 'store_id' in best.columns else [])
    summary = best.merge(segmentation, on=keys, how='left', suffixes=('', '_seg'))
    summary.to_csv(OUT/'sku_model_summary.csv', index=False)
    print('\nDAY 5 COMPLETE')
    print(f'Future forecast rows: {len(future):,}')
    print(f'Horizon: {HORIZON_DAYS} days')
    print('\nSelected model counts:')
    print(best.model.value_counts())
    print(f'\nOutputs saved to {OUT}')

if __name__ == '__main__':
    main()
