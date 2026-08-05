"""Inspect NIFTY sector indices in instruments.csv for the dynamic sector registry."""

import os

import pandas as pd

CSV_PATH = r"c:\Users\Romala\algo_trading_v2\data\instruments.csv"

# Map NIFTY sector index exchange symbol -> canonical sector name
SECTOR_INDEX_MAP = {
    "NIFTY IT": "IT",
    "NIFTY FMCG": "FMCG",
    "NIFTY PHARMA": "Pharma",
    "NIFTY AUTO": "Automobile",
    "NIFTY METAL": "Metals & Mining",
    "NIFTY MEDIA": "Media",
    "NIFTY ENERGY": "Energy",
    "NIFTY INFRA": "Infrastructure",
    "NIFTY REALTY": "Realty",
    "NIFTY OIL AND GAS": "Oil & Gas",
    "NIFTY CONSR DURBL": "Consumer Durables",
    "NIFTY HEALTHCARE": "Healthcare",
    "NIFTY CHEMICALS": "Chemicals",
    "NIFTY FIN SERVICE": "Financial Services",
    "NIFTY PSU BANK": "PSU Banks",
    "NIFTY PVT BANK": "Private Banks",
    "NIFTY COMMODITIES": "Commodities",
    "NIFTY CONSUMPTION": "Consumption",
    "NIFTY IND DEFENCE": "Defense",
    "NIFTY IND DIGITAL": "Technology",
    "NIFTY INDIA MFG": "Manufacturing",
    "NIFTY MULTI INFRA": "Infrastructure",
    "NIFTY RAILWAYS PSU": "Infrastructure",
    "NIFTY MOBILITY": "Automobile",
    "NIFTY EV": "Automobile",
    "NIFTY INTERNET": "Technology",
    "NIFTY CORE HOUSING": "Realty",
    "NIFTY HOUSING": "Realty",
    "NIFTY TRANS LOGIS": "Infrastructure",
    "NIFTY CAPITAL MKT": "Financial Services",
    "NIFTY MS FIN SERV": "Financial Services",
    "NIFTY MS IT TELCM": "Technology",
    "NIFTY NONCYC CONS": "Consumer",
    "NIFTY IND TOURISM": "Consumer",
    "NIFTY CPSE": "Energy",
    "NIFTY PSE": "Energy",
    "NIFTY SERV SECTOR": "Services",
    "NIFTY MNC": "MNC",
    "NIFTY TECK": "Technology",
    "NIFTY PSU BANK": "PSU Banks",
    "NIFTY FIN SERVICE": "Financial Services",
    "NIFTY AUTO": "Automobile",
    "NIFTY METAL": "Metals & Mining",
    "NIFTY ENERGY": "Energy",
    "NIFTY INFRA": "Infrastructure",
    "NIFTY MEDIA": "Media",
    "NIFTY PHARMA": "Pharma",
    "NIFTY FMCG": "FMCG",
    "NIFTY IT": "IT",
    "NIFTY REALTY": "Realty",
}


def main() -> None:
    if not os.path.exists(CSV_PATH):
        print(f"ERROR: {CSV_PATH} not found")
        return

    df = pd.read_csv(CSV_PATH)
    idx = df[df["segment"] == "INDICES"]

    print("=== NIFTY Sector Indices found in instruments.csv ===")
    found = []
    for exch_sym, sector in SECTOR_INDEX_MAP.items():
        match = idx[idx["tradingsymbol"] == exch_sym]
        if not match.empty:
            row = match.iloc[0]
            found.append((exch_sym, sector, int(row["instrument_token"])))
            print(f"  {exch_sym:25s} -> {sector:22s} token={row['instrument_token']}")

    print(f"\nTotal sector indices mapped: {len(found)}")
    print("\n=== All INDICES matching 'NIFTY' with sector-like names ===")
    nifty_idx = idx[idx["tradingsymbol"].str.contains("NIFTY", na=False)]
    for _, row in nifty_idx.iterrows():
        sym = row["tradingsymbol"]
        if any(k in sym.upper() for k in ("SECTOR", "IT ", "FMCG", "PHARMA", "AUTO", "METAL", "MEDIA", "ENERGY", "INFRA", "REALTY", "BANK", "FIN", "CONSR", "HEALTH", "CHEM", "COMMOD", "CONSUMP", "DEFENCE", "DIGITAL", "MFG", "OIL", "PSU", "PVT", "MNC", "TECK", "SERV")):
            print(f"  {sym:35s} token={row['instrument_token']}")


if __name__ == "__main__":
    main()

