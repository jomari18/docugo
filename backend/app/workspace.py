"""Who is asking? No login: each browser gets a random workspace id in a cookie."""

import os
import re
import uuid

import jwt
from fastapi import Depends, HTTPException, Request, Response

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
    # Headers can be faked by anyone calling the API directly, so we only trust
    # Netlify's client-IP header when the request carried a valid proxy signature.
    if getattr(request.state, "trusted_proxy", False):
        netlify_ip = request.headers.get("x-nf-client-connection-ip")
        if netlify_ip:
            return netlify_ip.strip()
    return request.client.host if request.client else "unknown"


def require_proxy(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """When PROXY_SECRET is set, only serve requests that Netlify signed (X-Nf-Sign JWT)."""
    request.state.trusted_proxy = False
    if not settings.proxy_secret or request.url.path == "/api/health":
        return
    token = request.headers.get("x-nf-sign", "")
    try:
        jwt.decode(token, settings.proxy_secret, algorithms=["HS256"], issuer="netlify")
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=403, detail="Forbidden") from exc
    request.state.trusted_proxy = True


def safe_name(filename: str | None) -> str:
    """Basename only, no control characters, at most 100 characters."""
    name = os.path.basename((filename or "").replace("\\", "/"))
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip()
    if len(name) > 100:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 100 - len(ext) - 1] + "." + ext) if dot and len(ext) <= 10 else name[:100]
    return name or "document.pdf"
