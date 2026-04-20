import csv, random, pathlib

base = pathlib.Path(r"D:\minri data\Snowflake-data-AI-agents\data\mock")
parcels_path = base / "parcels.csv"
subs_path = base / "substations.csv"

rows = []
with parcels_path.open("r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for i, row in enumerate(r, start=1):
        rows.append([
            f"S{i:06d}",
            row["PARCEL_ID"],
            row["ISO"],
            random.choice([69.0, 115.0, 138.0, 230.0, 345.0, 500.0]),
            round(random.uniform(25, 1500), 2),
            row["LAT"],
            row["LON"],
        ])

with subs_path.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["SUBSTATION_ID","PARCEL_ID","ISO","VOLTAGE_KV","CAPACITY_MW","LAT","LON"])
    w.writerows(rows)

print(f"Created {len(rows)} rows at: {subs_path}")
