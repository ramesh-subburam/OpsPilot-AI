from app.api.incidents import router as incidents_router
import asyncio
import json
import logging
import os
import time

from app.services.incident_store import (
    initialize_database,
    register_firing_alert,
    mark_resolved,
    mark_investigation_started,
    save_investigation_result,
    save_investigation_failure,
)
from datetime import datetime, timezone
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

# ==========================================
# LOGGING CONFIGURATION
# ==========================================

LOG_FILE = Path(
    os.getenv("OPSPILOT_LOG_FILE", "logs/app.log")
)

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("opspilot")
logger.setLevel(logging.INFO)

if not logger.handlers:
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter("%(message)s")
    )
    logger.addHandler(file_handler)

logger.propagate = False


def write_log(level, event, **fields):
    log_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": logging.getLevelName(level),
        "event": event,
        **fields,
    }

    logger.log(
        level,
        json.dumps(log_record, separators=(",", ":"))
    )


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="OpsPilot AI Sample Application",
    version="0.1.0",
)

initialize_database()
app.include_router(incidents_router)


# ==========================================
# PROMETHEUS METRICS
# ==========================================

REQUESTS = Counter(
    "opspilot_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

ERRORS = Counter(
    "opspilot_http_errors_total",
    "Total HTTP 5xx responses",
    ["path"],
)

LATENCY = Histogram(
    "opspilot_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)


# ==========================================
# REQUEST MONITORING MIDDLEWARE
# ==========================================

@app.middleware("http")
async def collect_metrics(request: Request, call_next):

    path = request.url.path

    if path == "/metrics":
        return await call_next(request)

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

    except Exception as exc:
        duration = time.perf_counter() - start_time

        REQUESTS.labels(
            request.method, path, "500"
        ).inc()

        ERRORS.labels(path).inc()

        LATENCY.labels(
            request.method, path
        ).observe(duration)

        write_log(
            logging.ERROR,
            "http_request_failed",
            method=request.method,
            path=path,
            status_code=500,
            duration_ms=round(duration * 1000, 2),
            error_type=type(exc).__name__,
        )

        raise

    duration = time.perf_counter() - start_time
    status = response.status_code

    REQUESTS.labels(
        request.method, path, str(status)
    ).inc()

    if status >= 500:
        ERRORS.labels(path).inc()

    LATENCY.labels(
        request.method, path
    ).observe(duration)

    write_log(
        logging.ERROR if status >= 500 else logging.INFO,
        "http_request",
        method=request.method,
        path=path,
        status_code=status,
        duration_ms=round(duration * 1000, 2),
    )

    return response


# ==========================================
# APPLICATION ENDPOINTS
# ==========================================

@app.get("/")
async def root():
    return {
        "project": "OpsPilot AI",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/slow")
async def slow():
    await asyncio.sleep(2)
    return {"message": "Slow request completed"}


@app.get("/simulate-error")
async def simulate_error():
    raise HTTPException(
        status_code=500,
        detail="Simulated application failure for OpsPilot AI",
    )


@app.get("/metrics")
async def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )

# ==========================================
# ALERTMANAGER WEBHOOK RECEIVER
# ==========================================



# ==========================================
# BACKGROUND AI INCIDENT INVESTIGATION
# ==========================================

def run_incident_investigation(
    alert: dict,
    incident_key: str,
):

    alertname = alert.get("alertname", "unknown")

    mark_investigation_started(incident_key)

    write_log(
        logging.INFO,
        "ai_investigation_started",
        alertname=alertname,
        incident_key=incident_key,
    )

    try:
        from app.agent.graph import investigation_graph

        result = investigation_graph.invoke({
            "alert": alert,
        })

        report = result.get("report", {})
        validation_status = result.get("validation_status", "unknown")

        save_investigation_result(
            incident_key,
            report,
            validation_status,
        )

        prometheus_data = result.get(
            "prometheus_evidence",
            {},
        )

        evidence_counts = {
            name: len(item.get("result", []))
            for name, item in prometheus_data.items()
            if isinstance(item, dict)
        }

        write_log(
            logging.INFO,
            "ai_investigation_completed",
            alertname=alertname,
            incident_key=incident_key,
            validation_status=validation_status,
            evidence_counts=evidence_counts,
            loki_log_count=len(result.get("loki_logs", [])),
            report=report,
        )

    except Exception as exc:

        try:
            save_investigation_failure(
                incident_key,
                f"{type(exc).__name__}: {exc}",
            )
        except Exception as db_exc:
            write_log(
                logging.ERROR,
                "incident_database_update_failed",
                incident_key=incident_key,
                error=str(db_exc)[:1000],
            )

        write_log(
            logging.ERROR,
            "ai_investigation_failed",
            alertname=alertname,
            incident_key=incident_key,
            error_type=type(exc).__name__,
            error=str(exc)[:1500],
        )


# ==========================================
# ALERTMANAGER WEBHOOK RECEIVER
# ==========================================

@app.post("/webhook/alerts")
async def receive_alerts(
    payload: dict,
    background_tasks: BackgroundTasks,
):

    alerts = payload.get("alerts", [])

    if not isinstance(alerts, list):
        raise HTTPException(
            status_code=400,
            detail="Invalid Alertmanager payload",
        )

    receiver = payload.get("receiver")
    overall_status = payload.get("status", "unknown")

    summaries = []
    queued = 0
    duplicates_skipped = 0

    for alert in alerts:

        if not isinstance(alert, dict):
            continue

        labels = alert.get("labels") or {}
        annotations = alert.get("annotations") or {}

        if not isinstance(labels, dict):
            labels = {}

        if not isinstance(annotations, dict):
            annotations = {}

        alert_status = alert.get("status", overall_status)
        alertname = labels.get("alertname", "unknown")

        summaries.append({
            "alertname": alertname,
            "status": alert_status,
            "severity": labels.get("severity", "unknown"),
            "service": labels.get("service", "unknown"),
            "path": labels.get("path", "unknown"),
            "summary": annotations.get("summary", ""),
        })

        if alert_status == "resolved":
            if alertname in {"HighHTTP500Errors", "KubernetesDeploymentUnavailable", "KubernetesPodCrashLoop"}:
                mark_resolved(alert)

        elif (
            alert_status == "firing"
            and alertname in {"HighHTTP500Errors", "KubernetesDeploymentUnavailable", "KubernetesPodCrashLoop"}
        ):

            incident_key, created = register_firing_alert(alert)

            if created:

                investigation_alert = {
                    "alertname": alertname,
                    "status": alert_status,
                    "labels": labels,
                    "annotations": annotations,
                    "fingerprint": alert.get("fingerprint"),
                    "startsAt": alert.get("startsAt"),
                }

                background_tasks.add_task(
                    run_incident_investigation,
                    investigation_alert,
                    incident_key,
                )

                queued += 1

            else:
                duplicates_skipped += 1

    write_log(
        logging.WARNING if overall_status == "firing" else logging.INFO,
        "alertmanager_webhook_received",
        receiver=receiver,
        status=overall_status,
        alert_count=len(alerts),
        investigations_queued=queued,
        duplicates_skipped=duplicates_skipped,
        alerts=summaries,
    )

    return {
        "accepted": True,
        "status": overall_status,
        "alert_count": len(alerts),
        "investigations_queued": queued,
        "duplicates_skipped": duplicates_skipped,
    }

