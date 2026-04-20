import csv, random, pathlib

base = pathlib.Path(r"D:\minri data\Snowflake-data-AI-agents\data\mock")
parcels_path = base / "parcels.csv"
out_path = base / "pipelines.csv"

pipeline_types = ["NAT_GAS", "LNG", "MULTI_PRODUCT", "CRUDE"]

rows = []
with parcels_path.open("r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for i, row in enumerate(r, start=1):
        rows.append([
            f"PL{i:06d}",
            row["PARCEL_ID"],
            row["ISO"],
            random.choice(pipeline_types),
            round(random.uniform(0.1, 80.0), 2),
            round(random.uniform(1000, 500000), 2),
        ])

with out_path.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["PIPELINE_ID","PARCEL_ID","ISO","PIPELINE_TYPE","DISTANCE_MILES","THROUGHPUT_MMBTU_DAY"])
    w.writerows(rows)

print(f"Created {len(rows)} rows at: {out_path}")
