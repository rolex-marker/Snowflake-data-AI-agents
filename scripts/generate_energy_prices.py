import csv, random, pathlib, datetime

base = pathlib.Path(r"D:\minri data\Snowflake-data-AI-agents\data\mock")
parcels_path = base / "parcels.csv"
out_path = base / "energy_prices.csv"

start_date = datetime.date(2025, 1, 1)
days = [0, 7, 14, 21, 28, 35]  # 6 price points per parcel

rows = []
with parcels_path.open("r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for i, row in enumerate(r, start=1):
        iso = row["ISO"]
        for d in days:
            dt = start_date + datetime.timedelta(days=d)
            rows.append([
                f"E{i:06d}_{d:03d}",
                iso,
                f"{iso}_NODE_{(i % 50) + 1:03d}",
                dt.isoformat(),
                round(random.uniform(10, 250), 2),
                round(random.uniform(-20, 80), 2),
                round(random.uniform(-5, 20), 2),
            ])

with out_path.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["PRICE_ID","ISO","NODE","PRICE_DATE","LMP_USD_MWH","CONGESTION_USD_MWH","LOSS_USD_MWH"])
    w.writerows(rows)

print(f"Created {len(rows)} rows at: {out_path}")
