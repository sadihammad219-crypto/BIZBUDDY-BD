from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")

API_BASE_URL = os.getenv(
    "BIZBUDDY_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


class APIError(Exception):
    """Raised when the BizBuddy backend request fails."""


def _request(
    method: str,
    path: str,
    *,
    params: dict | None = None,
    payload: dict | None = None,
    timeout: int = 30,
) -> Any:
    url = f"{API_BASE_URL}/{path.lstrip('/')}"

    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=payload,
            timeout=timeout,
        )

        response.raise_for_status()

    except requests.Timeout as exc:
        raise APIError(
            "Backend request timed out. Try again."
        ) from exc

    except requests.ConnectionError as exc:
        raise APIError(
            "Cannot connect to BizBuddy API. "
            "Make sure the FastAPI server is running."
        ) from exc

    except requests.HTTPError as exc:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        raise APIError(
            f"Backend error ({response.status_code}): {detail}"
        ) from exc

    if response.status_code == 204:
        return None

    try:
        return response.json()
    except ValueError as exc:
        raise APIError(
            "Backend returned an invalid JSON response."
        ) from exc


def api_get(
    path: str,
    params: dict | None = None,
    timeout: int = 30,
) -> Any:
    """Send a GET request to the BizBuddy backend."""

    return _request(
        "GET",
        path,
        params=params,
        timeout=timeout,
    )


def api_post(
    path: str,
    payload: dict,
    timeout: int = 120,
) -> Any:
    """Send a POST request to the BizBuddy backend."""

    return _request(
        "POST",
        path,
        payload=payload,
        timeout=timeout,
    )
