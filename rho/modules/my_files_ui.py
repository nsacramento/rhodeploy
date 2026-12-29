"""Rho — My Files page."""

import streamlit as st

from rho.modules import my_files as mf

_KIND = {"checklist": "Checklists", "note": "Notes", "file": "Files"}


def _esc(t):
    """Show text exactly as written: no markdown formatting."""
    for ch in "\\`*_{}[]<>#+-.!|~$:=^":
        t = t.replace(ch, "\\" + ch)
    return t


@st.fragment
def _run_checklist(doc_id, title, body):
    cl = mf.parse_checklist(body)
    if not cl["sections"]:
        st.info("This checklist is empty.")
        return
    st.caption("Read every item and do it. Ticks clear when you sign out. "
               "Rho needs internet, so keep your paper card in the airplane.")
    if cl["intro"]:
        st.caption(_esc(cl["intro"]))

    # Normal / Emergency / Reference, so an emergency is one tap away
    tabs = {"Normal": "normal", "EMERGENCY": "emergency", "Speeds & data": "reference"}
    tabs = {k: [i for i, s in enumerate(cl["sections"]) if s["style"] == v] for k, v in tabs.items()}
    tabs = {k: v for k, v in tabs.items() if v}
    tab = list(tabs)[0]
    if len(tabs) > 1:
        tab = st.segmented_control("Part", list(tabs), default=tab, key="ck_tab_%s" % doc_id,
                                   label_visibility="collapsed") or tab
    idx = tabs[tab]
    sk = "ck_sec_%s_%s" % (doc_id, tab)
    if st.session_state.get(sk) not in idx:
        st.session_state[sk] = idx[0]

    def _go(n):
        st.session_state[sk] = n

    if tab == "EMERGENCY":
        for n in idx:
            st.button(_esc(cl["sections"][n]["name"]), key="ck_e_%s_%d" % (doc_id, n), on_click=_go, args=(n,),
                      type="primary" if n == st.session_state[sk] else "secondary", use_container_width=True)
        i = st.session_state[sk]
    else:
        i = st.selectbox("Section", idx, key=sk, format_func=lambda n: cl["sections"][n]["name"])
    pos = idx.index(i)
    sec = cl["sections"][i]
    keys = ["ck_%s_%d_%d" % (doc_id, i, r) for r, row in enumerate(sec["rows"]) if row[0] == "item"]
    if sec["style"] == "emergency":
        st.error("**%s**" % _esc(sec["name"]))
    else:
        st.subheader(_esc(sec["name"]), anchor=False)
    for r, (kind, text, note) in enumerate(sec["rows"]):
        if kind == "item":
            st.checkbox("**%s**" % _esc(text) + ("  \u2003:blue[*%s*]" % _esc(note) if note else ""),
                        key="ck_%s_%d_%d" % (doc_id, i, r))
        elif kind == "box":
            if text:
                st.markdown("**%s**" % _esc(text))
            else:
                st.markdown("<hr style='margin:4px 0;border-color:#cbd5e1;'>", unsafe_allow_html=True)
        elif kind == "remark":
            st.caption(_esc(text))
        else:
            st.markdown("- " + _esc(text))
    left = [k for k in keys if not st.session_state.get(k)]
    if keys:
        if left:
            st.warning("%d of %d items left in this section" % (len(left), len(keys)))
        else:
            st.success("Section complete: %d of %d" % (len(keys), len(keys)))

    def _clear():
        for k in list(st.session_state.keys()):
            if str(k).startswith("ck_%s_" % doc_id):
                st.session_state[k] = False
        st.session_state[sk] = idx[0]
    c1, c2, c3 = st.columns(3)
    c1.button("Previous", key="ck_prev_%s" % doc_id, disabled=pos == 0, on_click=_go, args=(idx[pos - 1],), use_container_width=True)
    c2.button("Next section", key="ck_next_%s" % doc_id, disabled=pos == len(idx) - 1, on_click=_go,
              args=(idx[min(pos + 1, len(idx) - 1)],),
              type="primary" if not left else "secondary", use_container_width=True)
    c3.button("Start over", key="ck_reset_%s" % doc_id, on_click=_clear, use_container_width=True)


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
