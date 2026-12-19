import sys
from pathlib import Path

import requests

from ride_risk.exception import RideRiskException
from ride_risk.logger import logging
from ride_risk.utils import load_config, project_root


def build_url(config: dict, month: str) -> str:
    data = config["data"]
    return f"{data['base_url']}/{data['file_prefix']}_{month}.parquet"


def download_month(month: str, chunk_mb: int = 8) -> Path:
    try:
        config = load_config()
        raw_dir = project_root() / config["paths"]["raw_dir"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{config['data']['file_prefix']}_{month}.parquet"
        url = build_url(config, month)

        with requests.get(url, stream=True, timeout=60) as resp:
            resp.raise_for_status()
            expected = int(resp.headers.get("Content-Length", 0))
            if target.exists() and expected and target.stat().st_size == expected:
                logging.info("Already downloaded, skipping: %s", target.name)
                return target

            logging.info("Downloading %s (%.0f MB)", url, expected / 1024 / 1024)
            tmp = target.with_suffix(".part")
            with open(tmp, "wb") as f:
                for chunk in resp.iter_content(chunk_size=chunk_mb * 1024 * 1024):
                    f.write(chunk)

        size = tmp.stat().st_size
        if expected and size != expected:
            tmp.unlink()
            raise ValueError(f"Size mismatch for {month}: got {size}, expected {expected}")

        tmp.replace(target)
        logging.info("Saved %s (%.0f MB)", target.name, size / 1024 / 1024)
        return target
    except Exception as e:
        raise RideRiskException(e, sys) from e


if __name__ == "__main__":
    for m in load_config()["data"]["months"]:
        download_month(m)
