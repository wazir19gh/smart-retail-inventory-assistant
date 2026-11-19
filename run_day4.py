"""Day 4: train/test backtest, demand segmentation and candidate model evaluation."""
from pathlib import Path
import pandas as pd
from config import PROCESSED_DIR
from src.forecasting import chronological_split, evaluate_models, select_best_models

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs' / 'forecasting'
INPUT = PROCESSED_DIR / 'sales_standardized.csv'
TEST_DAYS = 28


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not INPUT.exists():
        raise FileNotFoundError(f'Missing {INPUT}. Run Day 2 first.')
    sales = pd.read_csv(INPUT, parse_dates=['date'])
    train, test = chronological_split(sales, TEST_DAYS)
    metrics, predictions, segmentation = evaluate_models(train, test)
    best = select_best_models(metrics)
    train.to_csv(OUT/'train_data.csv', index=False)
    test.to_csv(OUT/'test_data.csv', index=False)
    metrics.to_csv(OUT/'model_metrics.csv', index=False)
    predictions.to_csv(OUT/'test_predictions.csv', index=False)
    segmentation.to_csv(OUT/'sku_demand_segmentation.csv', index=False)
    best.to_csv(OUT/'best_model_by_sku.csv', index=False)
    print('\nDAY 4 COMPLETE')
    print(f'Train rows: {len(train):,} | Test rows: {len(test):,}')
    print(f'SKUs evaluated: {metrics.sku_id.nunique()}')
    print('\nDemand-pattern counts:')
    print(segmentation.demand_pattern.value_counts(dropna=False))
    print('\nMean metrics across SKU series (descriptive):')
    print(metrics.groupby('model')[['mae','wape','bias']].mean().sort_values('wape').round(4))
    print(f'\nOutputs saved to {OUT}')

if __name__ == '__main__':
    main()
