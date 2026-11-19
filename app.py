"""Week 1 Streamlit dashboard: history, demand pattern, backtest and forecast."""
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
SALES_FILE = ROOT/'data'/'processed'/'sales_standardized.csv'
OUT = ROOT/'outputs'/'forecasting'
FILES = {
    'metrics': OUT/'model_metrics.csv', 'predictions': OUT/'test_predictions.csv',
    'best': OUT/'best_model_by_sku.csv', 'segmentation': OUT/'sku_demand_segmentation.csv',
    'future': OUT/'future_forecasts.csv'
}
st.set_page_config(page_title='Smart Retail Inventory Assistant', layout='wide')
st.title('Smart Retail Inventory Assistant')
st.caption('Week 1 prototype — M5 historical sales and SKU-level demand forecasts.')
missing = [str(p) for p in [SALES_FILE, *FILES.values()] if not p.exists()]
if missing:
    st.warning('Run `python run_day4.py` and `python run_day5.py` first.')
    st.write('Missing files:', missing)
    st.stop()

@st.cache_data
def load_data():
    sales = pd.read_csv(SALES_FILE, parse_dates=['date'])
    frames = {k: pd.read_csv(p, parse_dates=['date'] if k in ('predictions','future') else None)
              for k,p in FILES.items()}
    return sales, frames

sales, data = load_data()
sku = st.sidebar.selectbox('Select SKU', sorted(sales.sku_id.astype(str).unique()))
chosen = sales[sales.sku_id.astype(str) == sku].copy()
store = None
if 'store_id' in chosen.columns:
    store = st.sidebar.selectbox('Select store', sorted(chosen.store_id.astype(str).unique()))
    chosen = chosen[chosen.store_id.astype(str) == store]

def subset(frame):
    result = frame[frame.sku_id.astype(str) == sku].copy()
    if store is not None and 'store_id' in result.columns:
        result = result[result.store_id.astype(str) == store]
    return result

metrics, preds, best = subset(data['metrics']), subset(data['predictions']), subset(data['best'])
segment, future = subset(data['segmentation']), subset(data['future'])
if chosen.empty:
    st.error('No sales history for this selection.')
    st.stop()
best_row = best.iloc[0] if not best.empty else None
seg_row = segment.iloc[0] if not segment.empty else None
c1,c2,c3,c4 = st.columns(4)
c1.metric('Historical units sold', f"{chosen.sales_qty.sum():,.0f}")
c2.metric('Mean daily sales', f"{chosen.sales_qty.mean():.2f}")
c3.metric('Demand pattern', seg_row.demand_pattern if seg_row is not None else 'N/A')
c4.metric('Selected model', best_row.model if best_row is not None else 'N/A')
st.subheader('Historical daily demand')
st.line_chart(chosen.sort_values('date').set_index('date')[['sales_qty']])
st.subheader('Backtest: actual vs candidate models')
if not preds.empty:
    wide = preds.pivot_table(index='date', columns='model', values='forecast', aggfunc='first')
    actual = preds.drop_duplicates('date').set_index('date').actual.rename('Actual')
    st.line_chart(pd.concat([actual,wide], axis=1).sort_index())
else:
    st.info('No backtest predictions available.')
st.subheader('Candidate-model metrics')
if not metrics.empty:
    st.dataframe(metrics[['model','mae','wape','bias']].sort_values('wape', na_position='last'), use_container_width=True)
    st.caption('WAPE is the primary selection metric; when actual test demand is zero, MAE is used. Bias is a diagnostic.')
else:
    st.info('No metrics available.')
st.subheader('Next 28 days — selected-model forecast')
if not future.empty:
    st.line_chart(future.sort_values('date').set_index('date')[['forecast_qty']])
    st.dataframe(future.sort_values('date'), use_container_width=True)
else:
    st.info('No future forecasts available.')
st.info('Inventory quantities and lead times are not connected yet. This prototype does not infer stockout or overstock risk from sales alone.')
