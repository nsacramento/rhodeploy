"""
Rho — My Files: private notes, checklists and uploads for one account.

Everything is protected in the database (row level security on user_documents and
on the private "user-files" storage bucket), not just hidden in the interface.

Checklist text format (plain text, so it can be typed, pasted or uploaded):
    # Title
    ## Section            ## ! Emergency section      ## = Reference section (no boxes)
    ### Box heading       (an empty ### ends the box)
    - Item | extra note
    // remark
    = reference line
"""

import re
import uuid
from datetime import datetime, timezone

from rho.modules.db import get_client

BUCKET = "user-files"
MAX_MB = 20
TYPES = ["pdf", "jpg", "jpeg", "png", "webp", "txt", "md", "csv", "docx", "xlsx"]


def _uid():
    r = get_client().auth.get_user()
    if not r or not r.user:
        raise RuntimeError("Please sign in again.")
    return r.user.id


def list_documents():
    """This account's documents, without the text bodies."""
    return (get_client().table("user_documents").select("id,kind,title,path,mime,size_bytes,updated_at")
            .eq("user_id", _uid()).order("title").execute().data or [])


def get_body(doc_id):
    rows = get_client().table("user_documents").select("body").eq("id", doc_id).execute().data or []
    return (rows[0].get("body") or "") if rows else ""


def save_text(kind, title, body, doc_id=None):
    """Create or update a note or checklist."""
    rec = {"kind": kind, "title": title.strip() or "Untitled", "body": body,
           "updated_at": datetime.now(timezone.utc).isoformat()}
    t = get_client().table("user_documents")
    if doc_id:
        rows = t.update(rec).eq("id", doc_id).execute().data
    else:
        rec["user_id"] = _uid()
        rows = t.insert(rec).execute().data
    if not rows:
        raise RuntimeError("Nothing was saved.")
    return rows[0]["id"]


def upload_file(name, data, mime):
    if len(data) > MAX_MB * 1024 * 1024:
        raise ValueError("%s is larger than %d MB." % (name, MAX_MB))
    uid = _uid()
    path = "%s/%s-%s" % (uid, uuid.uuid4().hex, re.sub(r"[^A-Za-z0-9._-]+", "_", name)[-80:])
    store = get_client().storage.from_(BUCKET)
    store.upload(path, data, {"content-type": mime or "application/octet-stream"})
    try:
        get_client().table("user_documents").insert({
            "user_id": uid, "kind": "file", "title": name, "path": path,
            "mime": mime, "size_bytes": len(data)}).execute()
    except Exception:
        store.remove([path])
        raise


def download_file(path):
    return get_client().storage.from_(BUCKET).download(path)


def delete_document(doc):
    if doc.get("path"):
        get_client().storage.from_(BUCKET).remove([doc["path"]])
    get_client().table("user_documents").delete().eq("id", doc["id"]).execute()


def parse_checklist(text):
    """
    Text -> {"title", "intro", "sections": [{"name", "style", "rows": [(kind, text, note)]}]}.
    Lines that match no marker are kept as items, so nothing is ever dropped.
    """
    title, sections, cur, intro = "", [], None, []

    def section(name="Checklist", style="normal"):
        s = {"name": name, "style": style, "rows": []}
        sections.append(s)
        return s
    for raw in text.splitlines():
        ln = raw.strip()
        if not ln:
            continue
        if ln.startswith("###"):
            cur = cur or section()
            cur["rows"].append(("box", ln[3:].strip(), ""))
        elif ln.startswith("##"):
            n = ln[2:].strip()
            style = {"!": "emergency", "=": "reference"}.get(n[:1], "normal")
            cur = section(n if style == "normal" else n[1:].strip(), style)
        elif ln.startswith("#") and not title:
            title = ln[1:].strip()
        elif ln.startswith("//") and cur is None:
            intro.append(ln[2:].strip())
        else:
            cur = cur or section()
            if ln.startswith("//"):
                cur["rows"].append(("remark", ln[2:].strip(), ""))
            elif ln.startswith("= "):
                cur["rows"].append(("ref", ln[2:].strip(), ""))
            else:
                body = ln[2:].strip() if ln[:2] in ("- ", "* ") else ln
                a, _, b = body.partition(" | ")
                cur["rows"].append(("item", a.strip(), b.strip()))
    return {"title": title, "intro": " ".join(intro), "sections": [s for s in sections if s["rows"]]}
