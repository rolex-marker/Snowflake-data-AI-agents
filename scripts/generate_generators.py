import csv, random, pathlib

base = pathlib.Path(r"D:\minri data\Snowflake-data-AI-agents\data\mock")
parcels_path = base / "parcels.csv"
out_path = base / "generators.csv"

fuel_types = ["GAS", "COAL", "WIND", "SOLAR", "NUCLEAR", "HYDRO"]

rows = []
with parcels_path.open("r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for i, row in enumerate(r, start=1):
        rows.append([
            f"G{i:06d}",
            row["PARCEL_ID"],
            row["ISO"],
            random.choice(fuel_types),
            round(random.uniform(5, 2500), 2),
            round(random.uniform(5.5, 14.5), 3),
            random.randint(2026, 2060),
        ])

with out_path.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["GENERATOR_ID","PARCEL_ID","ISO","FUEL_TYPE","CAPACITY_MW","HEAT_RATE","RETIREMENT_YEAR"])
    w.writerows(rows)

print(f"Created {len(rows)} rows at: {out_path}")
