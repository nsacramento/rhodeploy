"""
Rho — Supabase client, one per browser session.

Signing in stores that person's login on the client, and Supabase uses it to
decide which rows they may see. The client must therefore NEVER be shared
between visitors: it lives in st.session_state, so each browser session has its
own. Outside Streamlit (test scripts) a single module-level client is used.

Import pattern for all modules:
    from rho.modules.db import get_client
"""

import os
from dotenv import load_dotenv
from supabase import ClientOptions, create_client

load_dotenv()

_KEY = "_sb_client"
_script_client = None      # only for scripts running outside Streamlit


def _new_client():
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_ANON_KEY")
    if not url or not key:
        raise EnvironmentError("SUPABASE_URL and SUPABASE_ANON_KEY must be set in ~/rho/.env")
    # No background refresh: an abandoned tab would keep replacing the saved sign-in behind
    # the browser's back, and the browser's copy would stop working. auth.keep_fresh() does it.
    return create_client(url, key, options=ClientOptions(auto_refresh_token=False))


def _session_state():
    """This visitor's session state, or None when not running inside Streamlit."""
    try:
        import streamlit as st
        from streamlit.runtime import exists
        from streamlit.runtime.scriptrunner import get_script_run_ctx
    except ImportError:
        return None
    if get_script_run_ctx(suppress_warning=True) is not None:
        return st.session_state
    if exists():
        # A server is running but we can't tell whose session this is.
        # Refuse rather than risk handing out someone else's login.
        raise RuntimeError("get_client() was called outside a user session.")
    return None


def get_client():
    """Return this session's own Supabase client, creating it on first call."""
    global _script_client
    state = _session_state()
    if state is None:
        if _script_client is None:
            _script_client = _new_client()
        return _script_client
    if _KEY not in state:
        state[_KEY] = _new_client()
    return state[_KEY]


def drop_client():
    """Forget this session's client (called on sign-out)."""
    global _script_client
    state = _session_state()
    if state is None:
        _script_client = None
    elif _KEY in state:
        del state[_KEY]
