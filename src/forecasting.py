
"""Reusable daily SKU forecasting, backtesting and future forecast functions."""

import warnings
import numpy as np
import pandas as pd


# Croston-family smoothing parameters.
# Kept fixed for a simple and consistent prototype implementation.
CROSTON_ALPHA = 0.10
TSB_BETA = 0.10


def validate_sales(df):
    required = {'date', 'sku_id', 'sales_qty'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing required columns: {sorted(missing)}')

    out = df.copy()
    out['date'] = pd.to_datetime(out.date, errors='coerce')
    out['sales_qty'] = pd.to_numeric(out.sales_qty, errors='coerce')
    out = out.dropna(subset=['date', 'sku_id', 'sales_qty'])

    if (out.sales_qty < 0).any():
        raise ValueError('Negative sales_qty values found.')

    keys = ['date', 'sku_id'] + (
        ['store_id'] if 'store_id' in out.columns else []
    )

    if out.duplicated(keys).any():
        raise ValueError(f'Duplicate records found for keys {keys}.')

    return out.sort_values(keys).reset_index(drop=True)


def chronological_split(df, test_days=28):
    """Hold out the final N observations independently for each SKU/store."""
    if test_days < 1:
        raise ValueError('test_days must be positive.')

    df = validate_sales(df)
    keys = ['sku_id'] + (
        ['store_id'] if 'store_id' in df.columns else []
    )

    train, test = [], []

    for key, part in df.groupby(keys, sort=False):
        part = part.sort_values('date')

        if len(part) <= test_days:
            raise ValueError(
                f'Series {key} has {len(part)} rows; needs > {test_days}.'
            )

        train.append(part.iloc[:-test_days])
        test.append(part.iloc[-test_days:])

    return (
        pd.concat(train, ignore_index=True),
        pd.concat(test, ignore_index=True)
    )


def _ses(y, horizon):
    best_alpha, best_sse = 0.3, float('inf')

    for alpha in np.linspace(.05, .95, 19):
        level, sse = float(y[0]), 0.0

        for actual in y[1:]:
            sse += (actual - level) ** 2
            level = alpha * actual + (1-alpha) * level

        if sse < best_sse:
            best_alpha, best_sse = float(alpha), sse

    level = float(y[0])

    for actual in y[1:]:
        level = best_alpha * actual + (1-best_alpha) * level

    return np.repeat(max(level, 0.0), horizon)


def _ets(y, horizon, season_length=7):
    if len(y) < 2 * season_length:
        return _ses(y, horizon)

    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing

        with warnings.catch_warnings():
            warnings.simplefilter('ignore')

            fit = ExponentialSmoothing(
                y,
                trend='add',
                damped_trend=True,
                seasonal='add',
                seasonal_periods=season_length,
                initialization_method='estimated'
            ).fit(optimized=True, remove_bias=False)

        return np.asarray(fit.forecast(horizon), dtype=float)

    except Exception:
        return _ses(y, horizon)


# ---------------------------------------------------------------------
# Croston-family models
# ---------------------------------------------------------------------

def _croston_classic(y, horizon, alpha=CROSTON_ALPHA):
    """
    Croston's original method.

    Separately smooths:
      - Non-zero demand size
      - Inter-arrival interval between non-zero demands

    Zero-demand days are retained in the series.
    """
    y = np.asarray(y, dtype=float)
    nonzero_indices = np.flatnonzero(y > 0)

    if len(nonzero_indices) == 0:
        return np.zeros(horizon)

    first_idx = nonzero_indices[0]

    demand_size = float(y[first_idx])
    demand_interval = float(first_idx + 1)
    last_demand_idx = first_idx

    for idx in nonzero_indices[1:]:
        interval = float(idx - last_demand_idx)
        size = float(y[idx])

        demand_size = (
            alpha * size + (1 - alpha) * demand_size
        )

        demand_interval = (
            alpha * interval + (1 - alpha) * demand_interval
        )

        last_demand_idx = idx

    rate = demand_size / demand_interval

    return np.repeat(max(rate, 0.0), horizon)


def _croston_sba(y, horizon, alpha=CROSTON_ALPHA):
    """
    Croston's method with the Syntetos-Boylan Approximation bias correction.
    """
    y = np.asarray(y, dtype=float)
    nonzero_indices = np.flatnonzero(y > 0)

    if len(nonzero_indices) == 0:
        return np.zeros(horizon)

    first_idx = nonzero_indices[0]

    demand_size = float(y[first_idx])
    demand_interval = float(first_idx + 1)
    last_demand_idx = first_idx

    for idx in nonzero_indices[1:]:
        interval = float(idx - last_demand_idx)
        size = float(y[idx])

        demand_size = (
            alpha * size + (1 - alpha) * demand_size
        )

        demand_interval = (
            alpha * interval + (1 - alpha) * demand_interval
        )

        last_demand_idx = idx

    # SBA bias correction
    correction = 1 - (alpha / 2)
    rate = correction * demand_size / demand_interval

    return np.repeat(max(rate, 0.0), horizon)


def _tsb(y, horizon, alpha=CROSTON_ALPHA, beta=TSB_BETA):
    """
    Teunter-Syntetos-Babai method.

    Updates:
      - Probability of demand occurrence every period
      - Demand size only when demand is non-zero

    Useful for intermittent demand and changing demand occurrence
    probabilities, including declining demand patterns.
    """
    y = np.asarray(y, dtype=float)

    nonzero = y[y > 0]

    if len(nonzero) == 0:
        return np.zeros(horizon)

    # Initial estimates
    probability = float(np.mean(y > 0))
    demand_size = float(np.mean(nonzero))

    for actual in y:
        occurrence = 1.0 if actual > 0 else 0.0

        probability = (
            beta * occurrence + (1 - beta) * probability
        )

        if actual > 0:
            demand_size = (
                alpha * actual + (1 - alpha) * demand_size
            )

    rate = probability * demand_size

    return np.repeat(max(rate, 0.0), horizon)


def forecast_candidates(values, horizon, include_croston=True):
    """
    Generate forecasts from all applicable candidate models.

    Croston-family models can be switched on/off through include_croston.
    """
    y = pd.to_numeric(
        pd.Series(values), errors='coerce'
    ).fillna(0).to_numpy(float)

    y = np.clip(y, 0, None)

    if len(y) == 0 or horizon < 1:
        raise ValueError(
            'Need a non-empty series and positive horizon.'
        )

    last = y[-1]
    s7 = y[-7:] if len(y) >= 7 else np.repeat(last, 7)
    s28 = y[-28:] if len(y) >= 28 else np.resize(y, 28)

    candidates = {
        'Naive': np.repeat(last, horizon),
        'Mean': np.repeat(y.mean(), horizon),
        'MovingAverage_7': np.repeat(
            y[-min(7, len(y)):].mean(), horizon
        ),
        'SeasonalNaive_7': np.resize(s7, horizon),
        'SeasonalNaive_28': np.resize(s28, horizon),
        'SES': _ses(y, horizon),
        'HoltWinters_ETS': _ets(y, horizon),
    }

    if include_croston:
        candidates.update({
            'CrostonClassic': _croston_classic(y, horizon),
            'CrostonSBA': _croston_sba(y, horizon),
            'TSB': _tsb(y, horizon),
        })

    return candidates


def _metrics(actual, forecast):
    err = np.asarray(forecast) - np.asarray(actual)
    denom = float(np.abs(actual).sum())

    return {
        'mae': float(np.abs(err).mean()),
        'wape': (
            float(np.abs(err).sum() / denom)
            if denom else np.nan
        ),
        'bias': (
            float(err.sum() / denom)
            if denom else np.nan
        ),
        'actual_total': float(np.sum(actual)),
        'forecast_total': float(np.sum(forecast))
    }


def _is_intermittent_or_lumpy(segmentation_row):
    """
    Return True only when the SKU is classified as
    Intermittent or Lumpy.
    """
    if segmentation_row.empty:
        return False

    if 'demand_pattern' not in segmentation_row.columns:
        raise ValueError(
            "Segmentation output must contain 'demand_pattern'."
        )

    pattern = str(
        segmentation_row.iloc[0]['demand_pattern']
    ).strip().lower()

    return pattern in {'intermittent', 'lumpy'}


def evaluate_models(train, test):
    """
    Evaluate applicable candidate models for every SKU/store.

    Croston-family models are evaluated only for Intermittent and
    Lumpy SKUs. Existing models remain available to all SKUs.
    """
    from src.demand_segmentation import classify_demand_patterns

    train, test = validate_sales(train), validate_sales(test)

    keys = ['sku_id'] + (
        ['store_id'] if 'store_id' in train.columns else []
    )

    metric_rows, pred_rows, seg_rows = [], [], []

    for key, tr in train.groupby(keys, sort=True):
        key = key if isinstance(key, tuple) else (key,)
        identity = dict(zip(keys, key))

        te = test

        for col, val in identity.items():
            te = te[te[col] == val]

        tr, te = tr.sort_values('date'), te.sort_values('date')

        if te.empty:
            continue

        segmentation = classify_demand_patterns(tr)

        seg_rows.append({
            **identity,
            **segmentation.iloc[0].to_dict()
        })

        include_croston = _is_intermittent_or_lumpy(segmentation)

        actual = te.sales_qty.to_numpy(float)

        candidates = forecast_candidates(
            tr.sales_qty.to_numpy(float),
            len(te),
            include_croston=include_croston
        )

        for model, pred in candidates.items():
            pred = np.clip(np.asarray(pred, dtype=float), 0, None)

            metric_rows.append({
                **identity,
                'model': model,
                **_metrics(actual, pred)
            })

            for dt, a, p in zip(te.date, actual, pred):
                pred_rows.append({
                    **identity,
                    'date': dt,
                    'model': model,
                    'actual': float(a),
                    'forecast': float(p)
                })

    return (
        pd.DataFrame(metric_rows),
        pd.DataFrame(pred_rows),
        pd.DataFrame(seg_rows)
    )


def select_best_models(metrics):
    """Lowest WAPE; all-zero test window falls back to lowest MAE."""
    if metrics.empty:
        return pd.DataFrame()

    x = metrics.copy()
    x['_primary'] = x.wape.where(x.wape.notna(), x.mae)
    x['_mae'] = x.mae

    keys = ['sku_id'] + (
        ['store_id'] if 'store_id' in x.columns else []
    )

    x = x.sort_values(
        keys + ['_primary', '_mae', 'model']
    )

    return (
        x.groupby(keys, as_index=False)
        .first()
        .drop(columns=['_primary', '_mae'])
    )


def generate_future_forecasts(sales, best_models, horizon=28):
    """
    Refit the selected model on all available history and generate
    future forecasts.

    Croston-family candidates are enabled here so that a Croston model
    selected during backtesting can be refitted successfully.
    """
    sales = validate_sales(sales)

    keys = ['sku_id'] + (
        ['store_id'] if 'store_id' in sales.columns else []
    )

    rows = []

    for key, group in sales.groupby(keys, sort=True):
        key = key if isinstance(key, tuple) else (key,)
        identity = dict(zip(keys, key))

        selected = best_models

        for col, val in identity.items():
            selected = selected[selected[col] == val]

        if selected.empty:
            continue

        group = group.sort_values('date')
        model = selected.iloc[0].model

        candidates = forecast_candidates(
            group.sales_qty.to_numpy(float),
            horizon,
            include_croston=True
        )

        if model not in candidates:
            raise ValueError(
                f"Selected model '{model}' is not available "
                f"for SKU/store {identity}."
            )

        pred = candidates[model]

        dates = pd.date_range(
            group.date.max() + pd.Timedelta(days=1),
            periods=horizon,
            freq='D'
        )

        for dt, qty in zip(dates, np.clip(pred, 0, None)):
            rows.append({
                **identity,
                'date': dt,
                'selected_model': model,
                'forecast_qty': float(qty)
            })

    return pd.DataFrame(rows)
