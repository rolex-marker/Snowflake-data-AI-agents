import csv, random, pathlib

out = pathlib.Path(r"D:\minri data\Snowflake-data-AI-agents\data\mock\parcels.csv")
out.parent.mkdir(parents=True, exist_ok=True)

isos = ["SPP","PJM","ERCOT","MISO","CAISO","NYISO"]
counties = ["Travis","Harris","Cook","Maricopa","Bexar","Dallas","Tarrant","Clark","King","Fulton"]
states = ["TX","IL","AZ","OK","KS","CA","NY","GA","WA","NV"]

rows = 1000

with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "PARCEL_ID","ISO","COUNTY","STATE","LAT","LON","ACREAGE",
        "LAND_COST_USD","FLOOD_RISK_SCORE","INTERCONNECTION_DISTANCE_MILES"
    ])
    for i in range(1, rows + 1):
        w.writerow([
            f"P{i:06d}",
            random.choice(isos),
            random.choice(counties),
            random.choice(states),
            round(random.uniform(25.0, 49.0), 6),
            round(random.uniform(-124.0, -67.0), 6),
            round(random.uniform(5, 1200), 2),
            round(random.uniform(80000, 50000000), 2),
            round(random.uniform(0, 100), 2),
            round(random.uniform(0.2, 60), 2),
        ])

print(f"Created {rows} rows at: {out}")
