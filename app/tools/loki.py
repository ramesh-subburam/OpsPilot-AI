import os
import time
import httpx


LOKI_URL = os.getenv(
    "LOKI_URL",
    "http://localhost:3100"
).rstrip("/")


def query_error_logs(minutes: int = 10, limit: int = 15) -> list:
    """Retrieve recent HTTP 500 application logs from Loki."""

    end_ns = time.time_ns()
    start_ns = end_ns - minutes * 60 * 1_000_000_000

    logql = r'{job="opspilot-sample-app"} |= "\"status_code\":500"'

    response = httpx.get(
        f"{LOKI_URL}/loki/api/v1/query_range",
        params={
            "query": logql,
            "start": str(start_ns),
            "end": str(end_ns),
            "limit": limit,
            "direction": "backward",
        },
        timeout=10,
    )

    response.raise_for_status()

    payload = response.json()

    if payload.get("status") != "success":
        raise RuntimeError("Loki returned an unsuccessful query")

    logs = []

    for stream in payload.get("data", {}).get("result", []):
        labels = stream.get("stream", {})

        for timestamp, line in stream.get("values", []):
            logs.append({
                "timestamp_ns": timestamp,
                "labels": labels,
                "line": line[:1500],
            })

    logs.sort(
        key=lambda item: int(item["timestamp_ns"]),
        reverse=True,
    )

    return logs[:limit]
