from pathlib import Path
import pandas as pd

def load_m5_files(raw_dir, sales_file, calendar_file, prices_file=None):
    raw_dir = Path(raw_dir)
    sp, cp = raw_dir / sales_file, raw_dir / calendar_file
    if not sp.exists(): raise FileNotFoundError(f"Missing {sp}")
    if not cp.exists(): raise FileNotFoundError(f"Missing {cp}")
    sales, calendar = pd.read_csv(sp), pd.read_csv(cp)
    pp = raw_dir / prices_file if prices_file else None
    prices = pd.read_csv(pp) if pp and pp.exists() else None
    return sales, calendar, prices

def inspect_m5_files(sales, calendar, prices=None):
    print("\nSALES", sales.shape, "\n", sales.head(3))
    print("Items:", sales.item_id.nunique(), "Stores:", sales.store_id.nunique())
    print("\nCALENDAR", calendar.shape, "\n", calendar.head(3))
    print("Dates:", calendar.date.min(), "to", calendar.date.max())
    if prices is not None: print("\nPRICES", prices.shape, "\n", prices.head(3))
