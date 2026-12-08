import json

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.incident_store import (
    list_recent_incidents,
    get_incident,
    save_feedback,
    get_incident_stats,
)


router = APIRouter(
    prefix="/api",
    tags=["incident-management"],
)


class FeedbackRequest(BaseModel):

    feedback: Literal["up", "down"]

    comment: str | None = Field(
        default=None,
        max_length=1000,
    )


def serialize_incident(record: dict) -> dict:

    record = dict(record)

    raw_report = record.pop("report_json", None)

    if raw_report:
        try:
            record["report"] = json.loads(raw_report)
        except json.JSONDecodeError:
            record["report"] = None
    else:
        record["report"] = None

    return record


@router.get("/incidents")
def get_incidents(
    limit: int = Query(default=20, ge=1, le=100),
):

    records = list_recent_incidents(limit)

    incidents = [
        serialize_incident(record)
        for record in records
    ]

    return {
        "count": len(incidents),
        "incidents": incidents,
    }


@router.get("/incidents/{incident_key}")
def get_incident_detail(incident_key: str):

    record = get_incident(incident_key)

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return serialize_incident(record)


@router.post("/incidents/{incident_key}/feedback")
def submit_feedback(
    incident_key: str,
    payload: FeedbackRequest,
):

    saved = save_feedback(
        incident_key=incident_key,
        feedback=payload.feedback,
        comment=payload.comment,
    )

    if not saved:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return {
        "success": True,
        "incident_key": incident_key,
        "feedback": payload.feedback,
    }


@router.get("/stats")
def incident_statistics():

    return get_incident_stats()
