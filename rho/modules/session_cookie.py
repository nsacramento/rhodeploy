"""
Rho — the "stay signed in" cookie.

Reading: st.context.cookies has the browser's cookies on the very first run after a refresh.
Writing: a tiny script in the page. It writes only when this tab's value changes, so an idle
tab can't put an old sign-in back over a newer one.
"""

from urllib.parse import unquote

import streamlit as st

NAME = "rho_refresh"
DAYS = 30

_JS = """
export default function ({ data }) {
  const seen = (window.__rhoCookie = window.__rhoCookie || {});
  if (seen[data.name] === data.value) return;
  seen[data.name] = data.value;
  const secure = location.protocol === "https:" ? "; Secure" : "";
  document.cookie = data.name + "=" + encodeURIComponent(data.value) +
    "; Path=/; SameSite=Lax; Max-Age=" + (data.value ? data.days * 86400 : 0) + secure;
}
"""


def read():
    """The saved token, or None."""
    try:
        v = st.context.cookies.get(NAME)
    except Exception:
        return None
    return unquote(v) if v else None


@st.cache_resource
def _writer():
    return st.components.v2.component("rho_session_cookie", js=_JS)


def write(token):
    """Save the token in the browser. An empty value removes it. Call on every run."""
    with st.container(key="session_cookie"):
        _writer()(data={"name": NAME, "value": token or "", "days": DAYS}, key="session_cookie_writer")
