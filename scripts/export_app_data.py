import json
import shutil

import pandas as pd
import requests

from ride_risk.utils import load_config, project_root

GEOJSON_URLS = [
    "https://data.cityofnewyork.us/api/v3/views/8meu-9t5y/query.geojson?accessType=DOWNLOAD",
    "https://data.cityofnewyork.us/resource/8meu-9t5y.geojson?$limit=1000",
]


def round_coords(obj, digits=4):
    if isinstance(obj, float):
        return round(obj, digits)
    if isinstance(obj, list):
        return [round_coords(x, digits) for x in obj]
    return obj


def fetch_geojson() -> dict:
    errors = []
    for url in GEOJSON_URLS:
        try:
            resp = requests.get(url, timeout=120)
            resp.raise_for_status()
            data = resp.json()
        except (requests.RequestException, ValueError) as exc:
            errors.append(f"{url}: {exc}")
            continue
        if data.get("features"):
            print(f"GeoJSON downloaded from: {url}")
            return data
        errors.append(f"{url}: no features in response")
    raise SystemExit("could not download zone shapes:\n" + "\n".join(errors))


def zone_id_of(props: dict) -> int:
    for key, value in props.items():
        if key.lower().replace("_", "") == "locationid":
            return int(value)
    raise SystemExit(f"no location id in properties: {sorted(props)}")


root = project_root()
config = load_config()
artifacts = root / config["paths"]["artifacts_dir"]
assets = root / "app" / "assets"
assets.mkdir(parents=True, exist_ok=True)
test_start = pd.Timestamp(config["split"]["test_start"])

pred = pd.read_parquet(artifacts / "predictions.parquet")
out = pred.rename(
    columns={"lgbm": "score", "target_high_risk": "actual", "is_high_risk_now": "risk_now"}
)
out["zone_id"] = out["zone_id"].astype("int64").astype("int16")
out["score"] = out["score"].astype("float32")
out["actual"] = out["actual"].astype("int8")
out["risk_now"] = out["risk_now"].astype("int8")
out["period"] = out["hour_ts"].ge(test_start).map({True: "test", False: "validation"})
out["period"] = out["period"].astype("category")
out.to_parquet(assets / "predictions.parquet", index=False)

zones = pd.read_csv(root / "dbt" / "seeds" / "taxi_zone_lookup.csv")
zones = zones.rename(columns={"LocationID": "zone_id", "Borough": "borough", "Zone": "zone"})
zones[["zone_id", "borough", "zone"]].to_csv(assets / "zones.csv", index=False)

features = []
for feat in fetch_geojson()["features"]:
    geometry = feat.get("geometry")
    if not geometry:
        continue
    zone_id = zone_id_of(feat["properties"])
    features.append(
        {
            "type": "Feature",
            "id": zone_id,
            "properties": {"zone_id": zone_id},
            "geometry": {
                "type": geometry["type"],
                "coordinates": round_coords(geometry["coordinates"]),
            },
        }
    )
collection = {"type": "FeatureCollection", "features": features}
(assets / "zones.geojson").write_text(
    json.dumps(collection, separators=(",", ":")), encoding="utf-8"
)

for name in ["alert_curve.csv", "matched_volume.csv", "lgbm_metrics.json"]:
    shutil.copyfile(artifacts / name, assets / name)

for path in sorted(assets.iterdir()):
    print(f"{path.name:24s} {path.stat().st_size / 1024 / 1024:6.2f} MB")
print(f"zones in geojson: {len(features)}")
