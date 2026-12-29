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
    Returns the user dict (including refresh_token) on success; raises on failure.
    """
    response = get_client().auth.sign_in_with_password(
        {"email": email, "password": password}
    )
    if not response.user:
        raise RuntimeError(f"Sign-in failed: {response}")
    refresh_token = response.session.refresh_token if response.session else None
    return {"id": response.user.id, "email": response.user.email, "refresh_token": refresh_token}


def try_restore_session(refresh_token):
    """
    Restore a Supabase session from a saved refresh token.
    Returns (email, new_refresh_token) on success, or (None, None) on failure.
    Rotates the refresh token on every successful restore.
    """
    try:
        sb = get_client()
        response = sb.auth.refresh_session(refresh_token)
        if response and response.session and response.session.user:
            return (
                response.session.user.email,
                response.session.refresh_token,
            )
    except Exception:
        pass
    return None, None


def sign_out():
    """Sign out the current user and forget this session's client."""
    try:
        get_client().auth.sign_out()
    finally:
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
