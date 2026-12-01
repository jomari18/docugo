"""Who is asking? No login: each browser gets a random workspace id in a cookie."""

import os
import re
import uuid

from fastapi import Depends, Request, Response

from app.config import Settings, get_settings

COOKIE = "docugo_ws"
MAX_AGE = 24 * 60 * 60


def workspace_id(
    request: Request, response: Response, settings: Settings = Depends(get_settings)
) -> str:
    value = request.cookies.get(COOKIE, "")
    try:
        return str(uuid.UUID(value))
    except ValueError:
        new_id = str(uuid.uuid4())
        response.set_cookie(
            COOKIE,
            new_id,
            max_age=MAX_AGE,
            httponly=True,
            samesite="lax",
            secure=settings.cookie_secure,
        )
        return new_id


def client_ip(request: Request) -> str:
    netlify_ip = request.headers.get("x-nf-client-connection-ip")
    if netlify_ip:
        return netlify_ip.strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def safe_name(filename: str | None) -> str:
    """Basename only, no control characters, at most 100 characters."""
    name = os.path.basename((filename or "").replace("\\", "/"))
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip()
    if len(name) > 100:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 100 - len(ext) - 1] + "." + ext) if dot and len(ext) <= 10 else name[:100]
    return name or "document.pdf"
