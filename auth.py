"""
Rho — authentication module
Handles user sign-up, sign-in, and session management via Supabase Auth.

Uses the shared client from db.py so that the JWT session is visible to
all other modules (logbook, decisions, debrief, acs) via auth.uid() in RLS.

Usage:
    from rho.modules.auth import sign_up, sign_in, sign_out, get_user_id

    sign_up("pilot@example.com", "password123")
    sign_in("pilot@example.com", "password123")
    user_id = get_user_id()
    sign_out()
"""

import threading
import time

from supabase import AuthApiError

from rho.modules.db import get_client, drop_client


def sign_up(email, password, full_name=None, role=None):
    """
    Create a new Rho account.
    Stores full_name and role in user metadata so they survive email confirmation flow.
    Returns the user dict on success; raises on failure.
    """
    payload = {"email": email, "password": password}
    if full_name or role:
        payload["options"] = {"data": {"full_name": full_name or "", "role": role or "student"}}
    response = get_client().auth.sign_up(payload)
    if not response.user:
        raise RuntimeError(f"Sign-up failed: {response}")
    return {"id": response.user.id, "email": response.user.email}


def get_user_metadata():
    """
    Return the current user's metadata dict (full_name, role) from the auth record.
    Used to bootstrap the profile after email confirmation.
    """
    try:
        response = get_client().auth.get_user()
        if response and response.user:
            return response.user.user_metadata or {}
    except Exception:
        pass
    return {}


def sign_in(email, password):
    """
    Sign in to an existing Rho account.
    Returns the user dict on success; raises on failure.
    """
    response = get_client().auth.sign_in_with_password(
        {"email": email, "password": password}
    )
    if not response.user:
        raise RuntimeError(f"Sign-in failed: {response}")
    _remember(response.session)
    return {"id": response.user.id, "email": response.user.email}


# ── Staying signed in ─────────────────────────────────────────────────────────
# The browser keeps a refresh token in a cookie (session_cookie.py). Supabase replaces that
# token each time it is used, and signs the person out everywhere if an old one comes back
# later. So all tabs of one sign-in share the newest token here, one refresh at a time.

_REFRESH_BEFORE_S = 300
_FAMILY_KEEP_S = 12 * 3600
_families = {}                      # any recent token -> {"token": newest, "lock", "at"}
_families_lock = threading.Lock()


def _family(token):
    now = time.time()
    with _families_lock:
        for t in [t for t, f in _families.items() if now - f["at"] > _FAMILY_KEEP_S]:
            del _families[t]
        return _families.setdefault(token, {"token": token, "lock": threading.Lock(), "at": now})


def _remember(session):
    """Note this session's token and expiry on its own client."""
    sb = get_client()
    sb.rho_token = session.refresh_token if session else None
    sb.rho_expires = (session.expires_at if session else None) or time.time() + 3600
    return sb.rho_token


def _refresh(token):
    """
    Trade a refresh token for a live session on this client.
    Returns (status, email): "ok", "invalid" (sign in again) or "retry" (service trouble).
    """
    fam = _family(token)
    with fam["lock"]:
        for attempt in range(2):
            try:
                s = get_client().auth.refresh_session(fam["token"]).session
                if not s or not s.user:
                    return "invalid", None
                fam["token"], fam["at"] = s.refresh_token, time.time()
                with _families_lock:
                    _families[s.refresh_token] = fam
                _remember(s)
                return "ok", s.user.email
            except AuthApiError as e:
                if e.status in (400, 401, 403, 404):
                    return "invalid", None
            except Exception:
                pass
            if attempt == 0:
                time.sleep(1)
    return "retry", None


def restore_session(token):
    """Sign back in from the browser's saved token. Returns (status, email)."""
    return _refresh(token)


def keep_fresh():
    """
    Call on every page run while signed in. Renews the sign-in shortly before it expires.
    Returns "ok", "invalid" or "retry".
    """
    sb = get_client()
    token = getattr(sb, "rho_token", None)
    if not token or getattr(sb, "rho_expires", 0) - time.time() > _REFRESH_BEFORE_S:
        return "ok"
    return _refresh(token)[0]


def current_token():
    """The refresh token this browser should be holding, or None."""
    return getattr(get_client(), "rho_token", None)


def sign_out():
    """Sign out this browser only (other devices stay signed in) and forget its client."""
    token = current_token()
    try:
        get_client().auth.sign_out({"scope": "local"})
    except Exception as e:
        print(f"[Rho] Sign-out call failed: {e}")
    finally:
        with _families_lock:
            fam = _families.get(token)
            for t in [t for t, f in _families.items() if f is fam]:
                del _families[t]
        drop_client()


def get_current_user():
    """Return the currently signed-in user dict, or None."""
    try:
        response = get_client().auth.get_user()
        if response and response.user:
            return {"id": response.user.id, "email": response.user.email}
    except Exception:
        pass
    return None


def get_user_id():
    """
    Return the current user's UUID string, or None if not signed in.
    Pass this as user_id when saving flights, decisions, debriefs, and skills.
    """
    user = get_current_user()
    return user["id"] if user else None
