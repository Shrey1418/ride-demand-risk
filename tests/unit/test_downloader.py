from ride_risk.components.downloader import build_url


def test_build_url():
    config = {
        "data": {"base_url": "https://x.com/trip-data", "file_prefix": "fhvhv_tripdata"}
    }
    expected = "https://x.com/trip-data/fhvhv_tripdata_2024-01.parquet"
    assert build_url(config, "2024-01") == expected
