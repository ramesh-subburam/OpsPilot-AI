import os
import httpx


PROMETHEUS_URL = os.getenv(
    "PROMETHEUS_URL",
    "http://localhost:9090"
).rstrip("/")


def query_prometheus(query: str) -> list:
    """Execute a read-only instant query against Prometheus."""

    response = httpx.get(
        f"{PROMETHEUS_URL}/api/v1/query",
        params={"query": query},
        timeout=10,
    )

    response.raise_for_status()

    payload = response.json()

    if payload.get("status") != "success":
        raise RuntimeError("Prometheus returned an unsuccessful query")

    return payload["data"]["result"]


def collect_prometheus_evidence() -> dict:
    """Collect a small, fixed set of read-only incident metrics."""

    queries = {
        "application_up": (
            'up{job="opspilot-sample-app"}'
        ),
        "http_500_increase_5m": (
            'increase(opspilot_http_errors_total'
            '{path="/simulate-error"}[5m])'
        ),
        "http_500_total": (
            'opspilot_http_errors_total{path="/simulate-error"}'
        ),
        "active_alert": (
            'ALERTS{alertname="HighHTTP500Errors",'
            'alertstate="firing"}'
        ),
    }

    evidence = {}

    for name, query in queries.items():
        try:
            evidence[name] = {
                "query": query,
                "result": query_prometheus(query),
            }
        except Exception as exc:
            evidence[name] = {
                "query": query,
                "error": f"{type(exc).__name__}: {exc}",
            }

    return evidence
