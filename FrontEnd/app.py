import html
import json
import os
import requests
import streamlit as st

st.set_page_config(page_title="FactShield // AI Truth Engine", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap');
.stApp *:not(.st-icon):not(i):not(svg):not([data-testid="stIcon"]) { font-family: 'Plus Jakarta Sans', sans-serif !important; }
h1, h2, h3, h4, .brand-title { font-family: 'Space Grotesk', sans-serif !important; }
[data-testid="stHeader"], footer, #MainMenu { visibility: hidden; }
.stApp { background-color: #06080c !important; color: #f1f5f9 !important; }
div[data-testid="stMetric"], div[data-testid="stExpander"], div[data-baseweb="textarea"] {
    background-color: #111520 !important; border: 1px solid #1f2a40 !important; border-radius: 12px !important;
}
div[data-testid="stMetricValue"] { color: #00f0ff !important; font-weight: 700 !important; }
button[kind="primary"] { background-color: #ff3366 !important; border-color: #ff3366 !important; border-radius: 10px !important; }
.brand-title { text-align: center; font-size: 3.1rem; font-weight: 700; margin-bottom: 2px; }
.brand-sub { text-align: center; color: #94a3b8; margin-bottom: 20px; }
.audit-badge { display: inline-block; padding: 3px 10px; font-size: 0.72rem; font-weight: 700; border-radius: 4px; margin-right: 8px; }
.badge-VERIFIED { background: #123e2a; color: #79dfad; border: 1px solid #1f6445; }
.badge-PARTIALLY_VERIFIED, .badge-UNVERIFIED { background: #4b361a; color: #ffca85; border: 1px solid #6b4d24; }
.badge-DISPROVED { background: #4a1919; color: #ff9e9e; border: 1px solid #732a2a; }
.badge-NO_RECORDS { background: #2b2b2b; color: #aaaaaa; border: 1px solid #3d3d3d; }
</style>
<div class="brand-title"><span style="color:#00f0ff;">Fact</span><span style="color:#ff3366;">Shield</span></div>
<div class="brand-sub">Cyber-OSINT Misinformation & Claim Verification Engine</div>
""", unsafe_allow_html=True)

for key, default in [("last_audit", None), ("history", []), ("error", None), ("text_input", "")]:
    st.session_state.setdefault(key, default)

PRESETS = {
    "Acme Tech Merger (Mixed Fact & Rumor)": (
        "BREAKING NEWS: Industrial giant Acme Corp is acquiring the breakout AI unicorn BetaTech "
        "in a massive $5 billion deal. Rumors claim BetaTech CEO Sarah Jenkins will be abruptly ousted "
        "following the acquisition due to major corporate disagreements."
    ),
    "SpaceX Mars 2029 (Partially Verified)": (
        "URGENT: SpaceX has updated its public colonization roadmap, revealing plans to complete a "
        "manned Mars landing by 2029, with specialized Starship vessels targeted for late 2028."
    ),
    "Geneva Pandemic Treaty (Disproved)": (
        "Secretive globalist elites met in Geneva and signed a legally binding pandemic treaty "
        "granting absolute sovereignty to the WHO, bypassing national laws without citizen votes!"
    ),
    "Live OSINT Test (James Webb Space Telescope)": (
        "NASA launched the James Webb Space Telescope in December 2021 to observe the early universe "
        "in infrared light from the Sun-Earth L2 Lagrange point."
    ),
    "Keyboard Mash (Guardrail Rejection)": "asdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdf",
}


@st.dialog("💡 Sample Templates")
def show_presets():
    for label, text in PRESETS.items():
        if st.button(label, use_container_width=True):
            st.session_state.text_input = text
            st.rerun()


def to_markdown(data: dict) -> str:
    critic, auditor = data["critic_output"], data["auditor_output"]
    lines = [
        f"# FactShield Audit Report (`{data['request_id']}`)",
        f"- **Manipulation Score:** {critic['psychological_manipulation_score']}/10",
        f"- **Processing Time:** {data['processing_ms']} ms",
        f"\n## Verdict\n{critic['overall_verdict']}",
        f"\n## Summary\n{auditor['summary']}\n\n## Claims",
    ]
    for r in critic["reviews"]:
        lines.append(f"- **[{r['claim_id']}] ({r['status']})** {r['assertion_text']} — Sources: {', '.join(r['sources_found'])}")
    return "\n".join(lines)


_, workspace, _ = st.columns([1, 4, 1])
with workspace:
    c1, c2 = st.columns([4, 1])
    c1.subheader("📋 Audit Console")
    c2.button("💡 Templates", on_click=show_presets, use_container_width=True)

    text_val = st.text_area("Claim text", key="text_input", height=180, label_visibility="collapsed",
                            placeholder="Paste an article, social post, or claim (min 40 characters)...")

    if st.button("Initialize Deep Audit", type="primary", use_container_width=True):
        if not text_val.strip():
            st.warning("⚠️ Enter text before running an audit.")
        else:
            backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000/api/v1")
            with st.spinner("Running Guardrails → Auditor Agent → OSINT Critic..."):
                try:
                    res = requests.post(f"{backend_url}/audit", json={"text": text_val}, timeout=90)
                    if res.status_code == 200:
                        payload = res.json()
                        st.session_state.last_audit = payload
                        st.session_state.error = None
                        st.session_state.history.insert(0, payload)
                        st.session_state.history = st.session_state.history[:5]
                    elif res.status_code == 400:
                        detail = res.json().get("detail", {})
                        st.session_state.last_audit = None
                        st.session_state.error = f"**Guardrail Rejected ({detail.get('reason', 'Invalid input')}):** {detail.get('message', '')}"
                    else:
                        st.session_state.last_audit = None
                        st.session_state.error = f"Backend returned HTTP {res.status_code}: {res.text[:200]}"
                except requests.RequestException as err:
                    st.session_state.last_audit = None
                    st.session_state.error = f"Could not reach backend API at `{backend_url}` ({type(err).__name__})."
            st.rerun()

    if st.session_state.error:
        st.warning(st.session_state.error)

    elif st.session_state.last_audit:
        data = st.session_state.last_audit
        integrity, auditor, critic = data["integrity_metrics"], data["auditor_output"], data["critic_output"]
        score = critic["psychological_manipulation_score"]

        st.markdown("---")
        warnings = set(auditor.get("warnings", []) + critic.get("warnings", []))
        if warnings:
            st.caption("ℹ️ Mode notes: " + " | ".join(warnings))

        banner = st.info if score <= 3 else st.warning if score <= 7 else st.error
        banner(f"**VERDICT:** {critic['overall_verdict']}")

        m1, m2, m3 = st.columns(3)
        m1.metric("Manipulation Score", f"{score}/10", "Objective" if score <= 3 else "Suspect" if score <= 7 else "High Risk")
        m2.metric("Words Audited", auditor.get("original_word_count", 0))
        m3.metric("Latency / Request ID", f"{data['processing_ms']} ms", f"ID: {data['request_id']}")

        col_l, col_r = st.columns(2)
        with col_l:
            st.markdown("#### Detected Tactics")
            for tactic in critic.get("manipulation_tactics", []) or ["Objective Framing"]:
                st.markdown(f"- **{tactic}**")
        with col_r:
            st.markdown("#### Neutral Summary")
            st.caption(auditor.get("summary", ""))

        with st.expander("📂 Claim-by-Claim OSINT Verification", expanded=True):
            for r in critic.get("reviews", []):
                status_val = r.get("status", "NO_RECORDS")
                st.markdown(
                    f"<span class='audit-badge badge-{status_val}'>{status_val}</span>"
                    f"<strong>[{html.escape(r['claim_id'])}]</strong> {html.escape(r['assertion_text'])}",
                    unsafe_allow_html=True,
                )
                for src in r.get("sources_found", []):
                    st.markdown(f"- Source: [{src}]({src})" if src.startswith("http") else f"- Source: {src}")
                for disc in r.get("discrepancies", []):
                    st.markdown(f"- Note: *{disc}*")
                st.markdown("---")

        dl1, dl2 = st.columns(2)
        dl1.download_button("⬇️ Export JSON", json.dumps(data, indent=2), file_name=f"audit_{data['request_id']}.json")
        dl2.download_button("⬇️ Export Markdown", to_markdown(data), file_name=f"audit_{data['request_id']}.md")

    if len(st.session_state.history) > 1:
        with st.expander("🕘 Recent Session Audits"):
            for item in st.session_state.history:
                st.write(f"`{item['request_id']}` — Score {item['critic_output']['psychological_manipulation_score']}/10 — {item['auditor_output']['summary'][:90]}")