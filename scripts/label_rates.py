import duckdb

from ride_risk.utils import load_config, project_root

config = load_config()
db_path = (project_root() / config["paths"]["duckdb_path"]).as_posix()
con = duckdb.connect(db_path, read_only=True)
min_req = config["modeling"]["min_requests"]

variants = {
    "A  surge 2sd AND p90 x1.5 (original)": (
        "requests >= baseline_mean + 2 * baseline_std "
        "AND p90_wait_s >= 1.5 * baseline_p90_wait"
    ),
    "B  surge 1.5sd AND p90 x1.3": (
        "requests >= baseline_mean + 1.5 * baseline_std "
        "AND p90_wait_s >= 1.3 * baseline_p90_wait"
    ),
    "C  p90 x1.5 only": "p90_wait_s >= 1.5 * baseline_p90_wait",
    "D  p90 x1.3 only": "p90_wait_s >= 1.3 * baseline_p90_wait",
    "E  surge 2sd only": "requests >= baseline_mean + 2 * baseline_std",
}

eligible = f"""
    FROM int_zone_hour_baseline
    WHERE requests >= {min_req}
      AND valid_wait_trips >= {min_req}
      AND baseline_n = (SELECT max(baseline_n) FROM int_zone_hour_baseline)
"""

total = con.execute(f"SELECT count(*) {eligible}").fetchone()[0]
print(f"eligible cells (enough volume and full baseline): {total}")

for name, cond in variants.items():
    positives = con.execute(
        f"SELECT count(*) FILTER (WHERE {cond}) {eligible}"
    ).fetchone()[0]
    print(f"{name:40s} positives={positives:7d}  rate={100 * positives / total:5.2f}%")
