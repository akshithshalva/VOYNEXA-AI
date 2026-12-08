from time import time
from typing import Any

from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse

from .config import settings

oauth = OAuth()
if settings.google_oauth_configured:
    oauth.register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )


def current_user(request: Request) -> dict[str, str]:
    user: Any = request.session.get("user")
    if isinstance(user, dict):
        subject = user.get("sub")
        email = user.get("email")
        expires_at = user.get("expires_at")
        if (
            isinstance(subject, str)
            and subject
            and isinstance(email, str)
            and email
            and isinstance(expires_at, (int, float))
            and expires_at > time()
        ):
            return {"sub": subject, "email": email, "name": str(user.get("name") or email)}
        request.session.pop("user", None)

    if settings.authentication_required:
        raise HTTPException(status_code=401, detail="Sign in to access this resource")
    return {"sub": "local", "email": "local@tripmind.invalid", "name": "Local development"}


async def google_login(request: Request) -> RedirectResponse:
    if not settings.google_oauth_configured:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    redirect_uri = settings.google_redirect_uri or str(request.url_for("google_callback"))
    return await oauth.google.authorize_redirect(request, redirect_uri)


async def google_callback(request: Request) -> RedirectResponse:
    if not settings.google_oauth_configured:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    try:
        token = await oauth.google.authorize_access_token(request)
    except OAuthError as exc:
        raise HTTPException(status_code=400, detail="Google sign-in could not be completed") from exc

    user_info = token.get("userinfo")
    if not isinstance(user_info, dict):
        raise HTTPException(status_code=401, detail="Google did not return a verified user profile")
    subject = user_info.get("sub")
    email = user_info.get("email")
    email_verified = user_info.get("email_verified")
    if (
        not isinstance(subject, str)
        or not subject
        or not isinstance(email, str)
        or not email
        or not (email_verified is True or (isinstance(email_verified, str) and email_verified.casefold() == "true"))
    ):
        raise HTTPException(status_code=401, detail="A verified Google email is required")

    request.session.clear()
    request.session["user"] = {
        "sub": subject,
        "email": email,
        "name": str(user_info.get("name") or email),
        "expires_at": int(time()) + settings.session_max_age_seconds,
    }
    return RedirectResponse(settings.frontend_url, status_code=303)


def logout(request: Request) -> dict[str, bool]:
    request.session.clear()
    return {"ok": True}


def auth_status(request: Request) -> dict[str, Any]:
    try:
        user = current_user(request)
    except HTTPException:
        return {"authenticated": False, "required": settings.authentication_required, "user": None}
    authenticated = user["sub"] != "local"
    return {
        "authenticated": authenticated,
        "required": settings.authentication_required,
        "user": {"email": user["email"], "name": user["name"]} if authenticated else None,
    }
