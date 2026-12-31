import os

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/exports")
MAX_RANGE_DAYS = 366
API_KEY = os.environ["ACME_API_KEY"]
WEBHOOK = os.environ.get("ACME_WEBHOOK_URL")


@router.post("/")
def create(body: dict):
    if body["days"] > MAX_RANGE_DAYS:
        raise HTTPException(400, detail={"code": "range_too_long"})
    if body.get("busy"):
        raise HTTPException(409, detail={"code": "export_running"})
    return {"id": "exp_1", "status": "queued"}


@router.get("/{export_id}")
def read(export_id: str):
    return {"id": export_id}


@router.delete("/{export_id}")
def cancel(export_id: str):
    return {"id": export_id, "status": "cancelled"}
