"""CEAL minimal test client (Streamlit).

NOT the kid FE — just a thin client to POST a typed problem to the n8n webhook
and render the returned session so you can eyeball hints/twins/parent answer and
the grounding + spoil-check flags.

Run:
    pip install -r webui-test/requirements.txt
    WEBHOOK_URL=http://localhost:5678/webhook/ceal-session streamlit run webui-test/app.py

The parent answer(s) are hidden behind expanders to mimic the PIN-gated
parent view (real PIN gating lands in the FE later).
"""

from __future__ import annotations

import os

import requests
import streamlit as st

DEFAULT_URL = os.getenv("WEBHOOK_URL", "http://localhost:5678/webhook/ceal-session")

st.set_page_config(page_title="CEAL test client", page_icon="🧮")
st.title("🧮 CEAL — session test client")
st.caption("Typed problem → n8n → guardrails · RAG · session → learning session JSON")

with st.sidebar:
    st.header("Settings")
    webhook_url = st.text_input("n8n webhook URL", value=DEFAULT_URL)
    st.markdown(
        "Use the **Test URL** while the workflow editor is open, or the "
        "**Production URL** after activating the workflow."
    )

problem = st.text_area("Math problem", value="What is 20% of 80?", height=90)
attempt = st.text_input("Optional: the kid's failed attempt", value="")

if st.button("Coach me", type="primary"):
    payload = {"text": problem, "attempt": attempt or None}
    try:
        resp = requests.post(webhook_url, json=payload, timeout=90)
    except requests.RequestException as exc:
        st.error(f"Could not reach n8n webhook: {exc}")
        st.stop()

    if resp.status_code != 200:
        st.error(f"n8n returned {resp.status_code}")
        st.code(resp.text)
        st.stop()

    data = resp.json()

    # Refusal path (guardrails blocked the input)
    if data.get("allowed") is False:
        st.warning(f"Blocked ({data.get('reason_code')})")
        st.info(data.get("refusal", "This request was declined."))
        st.stop()

    # Session path
    c1, c2, c3 = st.columns(3)
    c1.metric("Skill", data.get("skill", "—"))
    c2.metric("Grounding", data.get("grounding", "—"))
    spoil = data.get("output_guardrails", {}).get("passed", data.get("spoil_check_passed"))
    c3.metric("Spoiler-safe", "✅" if spoil else "⚠️")
    st.caption(
        f"rag_hit={data.get('rag_hit')} · session_id={data.get('session_id', '')[:8]}…"
    )

    st.subheader("Progressive hints")
    for h in sorted(data.get("hints", []), key=lambda x: x.get("level", 0)):
        st.markdown(f"**Hint {h['level']}.** {h['text']}")

    st.subheader("Practice twins")
    for i, tw in enumerate(data.get("practice_twins", []), 1):
        st.markdown(f"**Twin {i}.** {tw['problem_text']}")
        with st.expander(f"Parent answer for twin {i}"):
            st.write(tw["parent_answer"])

    st.subheader("Parent view (gated)")
    with st.expander("Show final answer (parents only)"):
        st.write(data.get("parent_answer", "—"))
        if data.get("teaching_notes"):
            st.caption(data["teaching_notes"])

    with st.expander("Raw session JSON"):
        st.json(data)
