"""Rho — My Files page."""

import streamlit as st

from rho.modules import my_files as mf
from rho.modules.checklist_view import show_checklist

_KIND = {"checklist": "Checklists", "note": "Notes", "file": "Files"}


def _esc(t):
    """Show text exactly as written: no markdown formatting."""
    for ch in "\\`*_{}[]<>#+-.!|~$:=^":
        t = t.replace(ch, "\\" + ch)
    return t


def _run_checklist(doc_id, title, body):
    cl = mf.parse_checklist(body)
    if not cl["sections"]:
        st.info("This checklist is empty.")
        return
    st.caption("Read every item and do it. Ticks stay until you start over or close this tab. "
               "Keep your paper card in the airplane.")
    if cl["intro"]:
        st.caption(_esc(cl["intro"]))
    show_checklist(doc_id, body, cl)


def _delete_button(doc):
    flag = "mf_del_%s" % doc["id"]
    if not st.session_state.get(flag):
        if st.button("Delete", key="b" + flag):
            st.session_state[flag] = True
            st.rerun()
        return
    st.warning("Delete \"%s\"? This can't be undone." % _esc(doc["title"]))
    a, b = st.columns(2)
    if a.button("Yes, delete it", key="y" + flag, use_container_width=True):
        try:
            mf.delete_document(doc)
            st.session_state.mf_open = None
            st.session_state[flag] = False
            st.rerun()
        except Exception as e:
            st.error("Could not delete it: %s" % e)
    if b.button("Keep it", key="n" + flag, use_container_width=True):
        st.session_state[flag] = False
        st.rerun()


def _open(doc):
    if st.button("Back to My Files", key="mf_back"):
        st.session_state.mf_open = None
        st.rerun()
    st.subheader(_esc(doc["title"]), anchor=False)
    try:
        if doc["kind"] == "file":
            data = mf.download_file(doc["path"])
            if (doc.get("mime") or "").startswith("image/"):
                st.image(data)
            elif (doc.get("mime") or "").startswith("text/"):
                st.text(data.decode("utf-8", "replace"))
            st.download_button("Download", data, file_name=doc["title"], mime=doc.get("mime"), key="mf_dl")
        else:
            body = mf.get_body(doc["id"])
            if doc["kind"] == "checklist":
                _run_checklist(doc["id"], doc["title"], body)
            else:
                st.text(body)
            with st.expander("Edit"):
                with st.form("mf_edit"):
                    t = st.text_input("Title", value=doc["title"])
                    b = st.text_area("Text", value=body, height=360)
                    if st.form_submit_button("Save changes"):
                        mf.save_text(doc["kind"], t, b, doc["id"])
                        st.rerun()
    except Exception as e:
        st.error("Could not open this: %s" % e)
    st.divider()
    _delete_button(doc)


def page_my_files():
    st.header("My Files")
    st.caption("Your own notes, checklists and documents. Other Rho users, including a connected instructor, "
               "can't open them.")
    try:
        docs = mf.list_documents()
    except Exception as e:
        st.error("My Files isn't available right now: %s" % e)
        return
    doc = next((d for d in docs if d["id"] == st.session_state.get("mf_open")), None)
    if doc:
        _open(doc)
        return

    for kind in ("checklist", "note", "file"):
        group = [d for d in docs if d["kind"] == kind]
        if group:
            st.markdown("**%s**" % _KIND[kind])
            for d in group:
                if st.button(_esc(d["title"]), key="mf_o_%s" % d["id"], use_container_width=True):
                    st.session_state.mf_open = d["id"]
                    st.rerun()
    if not docs:
        st.info("Nothing here yet. Add your first checklist, note or file below.")

    st.divider()
    st.markdown("**Add something**")
    t1, t2, t3 = st.tabs(["Checklist", "Note", "Upload files"])
    n = st.session_state.get("mf_n", 0)      # new widget keys after each save, so the forms empty
    with t1:
        st.caption("Upload a text file, or type one: `## Section`, then `- Item` on each line. "
                   "Add ` | note` after an item for a side note.")
        up = st.file_uploader("Checklist text file", type=["txt", "md"], key="mf_ck_up%d" % n)
        txt = st.text_area("Or type it here", height=160, key="mf_ck_txt%d" % n,
                           placeholder="# My checklist\n## Before start\n- Seat belts – On")
        if st.button("Save checklist", key="mf_ck_save"):
            body = up.getvalue().decode("utf-8-sig", "replace") if up else txt
            cl = mf.parse_checklist(body)
            if not cl["sections"]:
                st.error("Add at least one item first.")
            else:
                _save(lambda: mf.save_text("checklist", cl["title"] or (up.name if up else "My checklist"), body), n)
    with t2:
        with st.form("mf_note%d" % n):
            t = st.text_input("Title")
            b = st.text_area("Note", height=200)
            if st.form_submit_button("Save note"):
                if t.strip() or b.strip():
                    _save(lambda: mf.save_text("note", t, b), n)
                else:
                    st.error("Write something first.")
    with t3:
        ups = st.file_uploader("PDFs, photos and documents, up to %d MB each" % mf.MAX_MB, type=mf.TYPES,
                               accept_multiple_files=True, key="mf_up%d" % n)
        if st.button("Save files", key="mf_up_save", disabled=not ups):
            _save(lambda: [mf.upload_file(u.name, u.getvalue(), u.type) for u in ups], n)


def _save(fn, n):
    try:
        fn()
    except Exception as e:
        st.error("Could not save: %s" % e)
        return
    st.session_state.mf_n = n + 1
    st.rerun()
