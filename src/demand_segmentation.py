"""ADI/CV² SKU demand-pattern classification on supplied history."""
import numpy as np
import pandas as pd

ADI_THRESHOLD = 1.32
CV2_THRESHOLD = 0.49


def classify_demand_patterns(sales: pd.DataFrame) -> pd.DataFrame:
    required = {'sku_id', 'sales_qty'}
    missing = required - set(sales.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    rows = []
    for sku, group in sales.groupby('sku_id', sort=True):
        x = pd.to_numeric(group.sales_qty, errors='coerce').dropna().clip(lower=0)
        nz = x[x > 0]
        if len(nz) == 0:
            adi = cv2 = np.nan
            mean_nz = std_nz = 0.0
            pattern = 'No Demand'
        else:
            adi = len(x) / len(nz)
            mean_nz = float(nz.mean())
            std_nz = float(nz.std(ddof=0))
            cv2 = (std_nz / mean_nz) ** 2 if mean_nz else np.nan
            if adi < ADI_THRESHOLD:
                pattern = 'Smooth' if cv2 < CV2_THRESHOLD else 'Erratic'
            else:
                pattern = 'Intermittent' if cv2 < CV2_THRESHOLD else 'Lumpy'
        rows.append({'sku_id': sku, 'adi': adi, 'cv2': cv2,
                     'nonzero_periods': len(nz), 'observed_periods': len(x),
                     'mean_nonzero_demand': mean_nz, 'std_nonzero_demand': std_nz,
                     'demand_pattern': pattern})
    return pd.DataFrame(rows)
