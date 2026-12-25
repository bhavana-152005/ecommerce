"""Sign in with Google (OpenID Connect, authorization code flow with PKCE).

Works once GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are set. The visitor is sent to
Google, signs in there, and comes back with a one-time code. The server swaps the code
for the visitor's name and email. Bellevoix never sees their Google password.
"""
import base64
import hashlib
import json
import os
import secrets
import time
from urllib.parse import urlencode

import httpx

AUTHORISE = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
ISSUERS = ("https://accounts.google.com", "accounts.google.com")


class GoogleError(Exception):
    pass


def enabled() -> bool:
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))


def begin(callback: str) -> tuple[str, str]:
    """The address to send the visitor to, and the secrets to keep in their cookie."""
    state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    query = {"client_id": os.environ["GOOGLE_CLIENT_ID"], "redirect_uri": callback, "response_type": "code",
             "scope": "openid email profile", "state": state, "nonce": nonce,
             "code_challenge": challenge, "code_challenge_method": "S256", "prompt": "select_account"}
    return f"{AUTHORISE}?{urlencode(query)}", f"{state}.{nonce}.{verifier}"


def finish(code: str, state: str, kept: str, callback: str) -> dict:
    """Check the answer from Google. Returns the visitor's id, email and name."""
    parts = (kept or "").split(".")
    if len(parts) != 3 or not code or not secrets.compare_digest(parts[0].encode(), (state or "").encode()):
        raise GoogleError("The sign-in expired or did not start here.")
    try:
        answer = httpx.post(TOKEN, timeout=10, data={
            "client_id": os.environ["GOOGLE_CLIENT_ID"], "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "code": code, "code_verifier": parts[2], "grant_type": "authorization_code", "redirect_uri": callback})
        answer.raise_for_status()
        # The token comes straight from Google over HTTPS, so its contents can be read directly.
        body = answer.json()["id_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
        raise GoogleError("Google did not confirm the sign-in.") from error
    if (claims.get("iss") not in ISSUERS or claims.get("aud") != os.environ["GOOGLE_CLIENT_ID"]
            or claims.get("nonce") != parts[1] or claims.get("exp", 0) < time.time()
            or claims.get("email_verified") is not True or not claims.get("sub") or not claims.get("email")):
        raise GoogleError("Google's answer did not match this sign-in.")
    email = claims["email"].strip().lower()
    return {"id": claims["sub"], "email": email, "name": (claims.get("name") or email.split("@")[0]).strip()[:80]}
