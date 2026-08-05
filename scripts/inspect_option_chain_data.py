from pathlib import Path
import pandas as pd

csv_path = Path('data/instruments.csv')
print('csv exists:', csv_path.exists())
if not csv_path.exists():
    raise SystemExit(1)

df = pd.read_csv(csv_path)
print('columns:', list(df.columns))
print('rows:', len(df))
print('name values sample:', df['name'].dropna().astype(str).unique()[:20])
print('instrument_type values:', sorted(df['instrument_type'].dropna().astype(str).unique())[:20])

for symbol in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
    subset = df[df['name'].astype(str).str.upper().str.contains(symbol, na=False)]
    print('\nSYMBOL', symbol, 'rows', len(subset))
    if subset.empty:
        continue
    print(subset[['name','tradingsymbol','segment','expiry','instrument_type','strike','instrument_token']].head(10).to_string(index=False))
    print('unique names sample:', subset['name'].dropna().astype(str).unique()[:10])
