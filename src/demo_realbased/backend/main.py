"""Ứng dụng FastAPI của web demo."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Demo gợi ý theo phiên")


class HealthResponse(BaseModel):
    status: Literal["ok"]


@app.get("/api/health")
def read_health() -> HealthResponse:
    return HealthResponse(status="ok")
