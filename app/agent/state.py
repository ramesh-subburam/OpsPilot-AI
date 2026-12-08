from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    alert: dict[str, Any]

    prometheus_evidence: dict[str, Any]

    loki_logs: list[dict[str, Any]]

    kubernetes_evidence: dict[str, Any]

    raw_model_output: str

    report: dict[str, Any]

    validation_status: str
