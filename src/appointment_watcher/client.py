"""Client for the arzt-direkt opening API."""

from __future__ import annotations

import datetime

import pydantic
import requests

from appointment_watcher import config


class Opening(pydantic.BaseModel):
    date: datetime.datetime
    display_string_names: str = pydantic.Field(default="", alias="displayStringNames")

    def key(self, termin_type_id: str) -> str:
        return f"{termin_type_id}|{self.date.isoformat()}|{self.display_string_names}"


class OpeningResponse(pydantic.BaseModel):
    status: int
    openings: list[Opening]


class ArztDirektClient:
    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()

    def fetch_openings(self, termin_type_id: str) -> list[Opening]:
        response = self.session.get(
            f"{config.API_BASE}/opening",
            params={
                "localityIds": "",
                "instance": config.INSTANCE_ID,
                "terminSucheIdent": termin_type_id,
                "forerunTime": "0",
            },
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        parsed = OpeningResponse.model_validate(response.json())
        if parsed.status != 200:
            raise RuntimeError(f"API returned status {parsed.status} for type {termin_type_id}")
        return parsed.openings
