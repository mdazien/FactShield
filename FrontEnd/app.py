import streamlit as st
import requests
import time
import os

# 1. Page Configuration Setup (Must be first Streamlit command)
st.set_page_config(
    page_title="FactShield // AI Truth Engine",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. Premium Cyberpunk High-Contrast Design System
# Excludes icons/SVGs from font overrides, styles metrics dynamically, and guarantees high alert text contrast.
st.markdown("""
    <style>
    /* Import modern typography */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@500;700&display=swap');
    
    /* 1. Surgical font targeting: Exclude icon layers to resolve Streamlit expander arrow overlap bug */
    .stApp *:not(.st-icon):not(i):not(svg):not([data-testid="stIcon"]) {
        font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
    }
    h1, h2, h3, h4, .glowing-title {
        font-family: 'Space Grotesk', -apple-system, sans-serif !important;
    }

    /* Animation fade-ins for rendering dashboards */
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(12px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .animated-section {
        animation: fadeInUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards;
    }

    /* Layout cleaning */
    [data-testid="stHeader"] {visibility: hidden;}
    footer {visibility: hidden;}
    #MainMenu {visibility: hidden;}
    
    /* Cyberpunk Midnight Background */
    .stApp {
        background-color: #06080c !important;
        color: #f1f5f9 !important;
    }
    
    /* Spacious and styled Metric cards to prevent squishing */
    div[data-testid="stMetric"] {
        background-color: #111520 !important;
        border: 1px solid #1f2a40 !important;
        border-radius: 12px !important;
        padding: 22px 24px !important;
        margin-bottom: 12px !important;
        width: 100% !important;
    }
    
    div[data-testid="stMetricValue"] {
        color: #00f0ff !important; /* Bright Cyber Cyan */
        font-weight: 700 !important;
        font-size: 2.2rem !important;
    }
    
    /* Text input containers and expander boxes */
    div[data-baseweb="textarea"] {
        background-color: #111520 !important;
        border: 1px solid #1f2a40 !important;
        border-radius: 12px !important;
    }
    
    div[data-testid="stExpander"] {
        background-color: #111520 !important;
        border: 1px solid #1f2a40 !important;
        border-radius: 12px !important;
    }

    /* Force high-contrast clear white text inside st.info and st.error alerts */
    div[data-testid="stNotification"] {
        background-color: #111520 !important;
        border: 1px solid #1f2a40 !important;
        border-radius: 12px !important;
    }
    
    div[data-testid="stNotification"] p, div[data-testid="stNotification"] span {
        color: #ffffff !important;
        font-weight: 600 !important;
        font-size: 1.1rem !important;
    }

    /* Glowing Cyberpunk Title Element styling */
    .glowing-title {
        text-align: center;
        font-size: 3.5rem;
        font-weight: 900;
        letter-spacing: -1.5px;
        margin-top: 5px;
        margin-bottom: 2px;
    }
    
    .glowing-subtitle {
        text-align: center;
        color: #94a3b8;
        font-size: 1.05rem;
        margin-bottom: 25px;
        letter-spacing: 1px;
        font-weight: 400;
    }

    /* Primary Coral Pink Call To Action Buttons */
    button[kind="primary"] {
        background-color: #ff3366 !important;
        border-color: #ff3366 !important;
        border-radius: 12px !important;
        transition: all 0.3s ease !important;
    }
    button[kind="primary"]:hover {
        background-color: #e62e5c !important;
        border-color: #e62e5c !important;
        box-shadow: 0 0 15px rgba(255, 51, 102, 0.45) !important;
    }
    </style>
    
    <div class="glowing-title">
        <span style="color: #00f0ff;">Fact</span><span style="color: #ff3366;">Shield</span>
    </div>
    <div class="glowing-subtitle">High-Contrast Cyber-OSINT Truth Verification System</div>
""", unsafe_allow_html=True)

# 3. Persistent Session State Verification
if "last_audit_data" not in st.session_state:
    st.session_state.last_audit_data = None
if "last_input_text" not in st.session_state:
    st.session_state.last_input_text = ""
if "error_state" not in st.session_state:
    st.session_state.error_state = None
if "text_area_key" not in st.session_state:
    st.session_state.text_area_key = ""

# Preset database setup
PRESETS = {
    "Acme Tech Merger (Verified Fact & CEO rumor)": (
        "BREAKING NEWS: Industrial giant Acme Corp is acquiring the breakout artificial "
        "intelligence unicorn BetaTech in a massive deal valued at $5 billion. This groundbreaking "
        "merger is poised to rewrite tech history. Rumors are circulating that BetaTech's "
        "visionary CEO Sarah Jenkins will be abruptly ousted and step down following the acquisition "
        "due to major disagreements about corporate direction."
    ),
    "SpaceX Mars Ambitions (Partially Verified Fact)": (
        "URGENT WARNING: Elon Musk's SpaceX has officially updated its public space colonization "
        "framework, revealing revolutionary, imminent plans to complete its first manned Mars colony "
        "landing by 2029. Humanity's multi-planetary transition is finally here, with specialized Starship "
        "vessels scheduled for takeoff as early as late 2028."
    ),
    "Geneva Pandemic Treaty (Disproved Rumor)": (
        "The secretive globalist elite have completed a clandestine health summit in Geneva. "
        "Reliable sources confirm that they have finalized and signed a legally binding pandemic "
        "response treaty, granting absolute sovereignty control to the WHO during future emergency lockdowns. "
        "This forced power grab bypasses local national laws without citizen votes!"
    ),
    "Keyboard Mash (Fails Guardrails)": (
        "asdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdfasdf"
    )
}

# 4. Pop-up Modal template selector (@st.dialog)
@st.dialog("💡 Preset Templates")
def template_modal():
    st.markdown("Select a scenario below to instantly populate the audit console input area:")
    for name, content in PRESETS.items():
        if st.button(name, key=f"modal_btn_{name}", use_container_width=True):
            st.session_state.text_area_key = content
            st.rerun()

# 5. Visual Pipeline Tracker Drawer
def draw_pipeline(step: int):
    """
    Renders a custom horizontal data-flow progress map mapping active nodes.
    """
    p_cols = st.columns([4, 1, 4, 1, 4])
    
    # State mapping (0 = Pending, 1 = Processing, 2 = Passed)
    states = [0, 0, 0]
    if step == 1:
        states = [1, 0, 0]
    elif step == 2:
        states = [2, 1, 0]
    elif step == 3:
        states = [2, 2, 1]
    elif step == 4:
        states = [2, 2, 2]
        
    # --- Node 1: Guardrails ---
    with p_cols[0]:
        if states[0] == 0:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #232d3f; color:#64748b;'>🔒 Guardrails<br><small>Pending</small></div>", unsafe_allow_html=True)
        elif states[0] == 1:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #00f0ff; color:#00f0ff; background-color:rgba(0,240,255,0.06); font-weight:600;'>🛡️ Guardrails<br><small>⚡ Filtering Spams...</small></div>", unsafe_allow_html=True)
        elif states[0] == 2:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #10b981; color:#10b981; background-color:rgba(16,185,129,0.06);'>✅ Guardrails<br><small>Passed</small></div>", unsafe_allow_html=True)
            
    # Connector Arrow 1
    with p_cols[1]:
        st.markdown("<div style='text-align:center; padding-top:22px; color:#334155; font-weight:bold;'>➔</div>", unsafe_allow_html=True)
        
    # --- Node 2: Auditor Agent ---
    with p_cols[2]:
        if states[1] == 0:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #232d3f; color:#64748b;'>🧐 Auditor Agent<br><small>Pending</small></div>", unsafe_allow_html=True)
        elif states[1] == 1:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #ff3366; color:#ff3366; background-color:rgba(255,51,102,0.06); font-weight:600;'>🧐 Auditor Agent<br><small>⚡ Extracting Facts...</small></div>", unsafe_allow_html=True)
        elif states[1] == 2:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #10b981; color:#10b981; background-color:rgba(16,185,129,0.06);'>✅ Auditor Agent<br><small>Cleaned</small></div>", unsafe_allow_html=True)
            
    # Connector Arrow 2
    with p_cols[3]:
        st.markdown("<div style='text-align:center; padding-top:22px; color:#334155; font-weight:bold;'>➔</div>", unsafe_allow_html=True)
        
    # --- Node 3: Critic Agent ---
    with p_cols[4]:
        if states[2] == 0:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #232d3f; color:#64748b;'>🧠 Critic Agent<br><small>Pending</small></div>", unsafe_allow_html=True)
        elif states[2] == 1:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #a855f7; color:#a855f7; background-color:rgba(168,85,247,0.06); font-weight:600;'>🧠 Critic Agent<br><small>⚡ Cross-Checking...</small></div>", unsafe_allow_html=True)
        elif states[2] == 2:
            st.markdown("<div style='text-align:center; padding:12px; border-radius:10px; border:1px solid #10b981; color:#10b981; background-color:rgba(16,185,129,0.06);'>✅ Critic Agent<br><small>Evaluated</small></div>", unsafe_allow_html=True)

# 6. Centered Single-Column Workspace Configuration (No Sidebar)
col_spacer_l, col_workspace, col_spacer_r = st.columns([1, 4, 1])

with col_workspace:
    # Interface control buttons
    ctrl_col1, ctrl_col2 = st.columns([4, 1])
    with ctrl_col1:
        st.subheader("📋 Audit Arena")
    with ctrl_col2:
        # Trigger popup modal directly next to the header
        st.button("💡 Sample Templates", on_click=template_modal, use_container_width=True, help="Nothing in mind? Click to view ready template presets.")
    
    # Text input mapped directly to persistent session states
    input_text = st.text_area(
        "Paste claims context here:",
        key="text_area_key",
        placeholder="Paste an article, social post, or text snippet here (minimum 40 characters required)...",
        height=200,
        label_visibility="collapsed"
    )
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Dynamic button placeholder state
    interactive_placeholder = st.empty()
    submit_audit = interactive_placeholder.button("Initialize Deep Audit", use_container_width=True, type="primary")
    
    if submit_audit:
        if not input_text.strip():
            st.warning("⚠️ Enter some content first before launching the audit!")
        else:
            # Replace trigger button with active collapsed status steps
            with interactive_placeholder.container():
                pipeline_area = st.empty()
                
                # Step 1: Guardrails active
                with pipeline_area.container():
                    draw_pipeline(1)
                time.sleep(1.0)
                
                # Step 2: Querying backend / Auditor active
                with pipeline_area.container():
                    draw_pipeline(2)
                
                try:
                    backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000/api/v1")
                    response = requests.post(
                        f"{backend_url}/audit",
                        json={"text": input_text},
                        timeout=90  # 90-second timeout to allow LLM agents adequate processing headroom
                    )
                    api_ok = (response.status_code == 200)
                    
                    if api_ok:
                        # Step 3: Critic active
                        with pipeline_area.container():
                            draw_pipeline(3)
                        time.sleep(1.2)
                        
                        # Step 4: Complete
                        with pipeline_area.container():
                            draw_pipeline(4)
                        time.sleep(1.0)
                        
                        st.session_state.last_audit_data = response.json()
                        st.session_state.last_input_text = input_text
                        st.session_state.error_state = None
                        
                        # Clear tracker workspace on completion
                        pipeline_area.empty()
                        
                    elif response.status_code == 400:
                        st.session_state.last_audit_data = None
                        st.session_state.error_state = {
                            "title": "🛑 Bouncer Says No",
                            "message": "The security guardrail rejected this text. It either looks like spam or keyboard mashing. Give us some real human words to work with!"
                        }
                    else:
                        st.session_state.last_audit_data = None
                        st.session_state.error_state = {
                            "title": "😵 Brain Freeze",
                            "message": "The AI tried to process that and just bluescreened. Something went wrong on our end."
                        }
                        
                except requests.exceptions.Timeout:
                    st.session_state.last_audit_data = None
                    st.session_state.error_state = {
                        "title": "🥱 The Detective Fell Asleep",
                        "message": "Whoa, that was a massive wall of text. The internet detective timed out trying to read all of it. Try pasting a slightly shorter snippet!"
                    }
                    
                except requests.exceptions.ConnectionError:
                    st.session_state.last_audit_data = None
                    st.session_state.error_state = {
                        "title": "🔌 Brain Disconnected",
                        "message": "We can't reach the AI brain right now. The backend server might be taking a nap. (Make sure your FastAPI engine is running!)"
                    }
                    
                except Exception:
                    st.session_state.last_audit_data = None
                    st.session_state.error_state = {
                        "title": "😵 Brain Freeze",
                        "message": "The AI tried to process that and just bluescreened. Something went wrong on our end."
                    }
            
            # Refresh app layout to paint results
            st.rerun()

    # 7. User-Friendly Snarky Error UI Rendering (No Stack Traces Leaked)
    if st.session_state.error_state:
        st.markdown("<div class='animated-section'>", unsafe_allow_html=True)
        st.markdown("---")
        
        err_title = st.session_state.error_state.get("title", "Execution Issue")
        err_message = st.session_state.error_state.get("message", "Something went wrong.")
        
        st.warning(f"### {err_title}\n\n{err_message}")
        st.markdown("</div>", unsafe_allow_html=True)
        
    elif st.session_state.last_audit_data:
        st.markdown("<div class='animated-section'>", unsafe_allow_html=True)
        st.markdown("---")
        
        integrity = st.session_state.last_audit_data.get("integrity_metrics", {})
        auditor = st.session_state.last_audit_data.get("auditor_output", {})
        critic = st.session_state.last_audit_data.get("critic_output", {})
        
        verdict_text = critic.get("overall_verdict", "No verdict generated.")
        manipulation_score = critic.get("psychological_manipulation_score", 1)
        
        st.markdown("### 📊 Verification Analysis Dashboard")
        
        # --- Verdict displayed first in clean native elements ---
        st.markdown("#### The Verdict")
        if manipulation_score <= 3:
            st.info(f"🧬 **EXECUTIVE VERDICT (HIGHLY OBJECTIVE):**  \n{verdict_text}")
        elif manipulation_score <= 7:
            st.warning(f"🧬 **EXECUTIVE VERDICT (MODERATE SUSPICION):**  \n{verdict_text}")
        else:
            st.error(f"🧬 **EXECUTIVE VERDICT (MANIPULATIVE PATTERNS):**  \n{verdict_text}")
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- Telemetry/Metrics placed BELOW the Verdict with Spacious Formatting ---
        metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
        with metrics_col1:
            st.metric(
                label="Threat Score Index",
                value=f"{manipulation_score}/10",
                delta="OBJECTIVE FRAME" if manipulation_score <= 3 else "SUSPECT FRAME" if manipulation_score <= 7 else "DECEPTIVE FRAME",
                delta_color="normal" if manipulation_score <= 3 else "off" if manipulation_score <= 7 else "inverse"
            )
        with metrics_col2:
            st.metric(
                label="Words Audited",
                value=auditor.get("original_word_count", 0)
            )
        with metrics_col3:
            ratio = integrity.get("vowel_consonant_ratio", 0.0)
            st.metric(
                label="Linguistic Signature (V/C)",
                value=f"{ratio:.2f}",
                delta="Valid Human" if (0.2 <= ratio <= 3.0) else "Anomalous Density"
            )
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- Secondary Analysis Panels ---
        col_tactics, col_summary = st.columns([1, 1])
        
        with col_tactics:
            st.markdown("#### Detected Deception Tactics")
            tactics = critic.get("manipulation_tactics", [])
            if tactics:
                for tactic in tactics:
                    st.markdown(f"✔️ **{tactic}**")
            else:
                st.markdown("✨ *No overt psychological tactics detected. Text maintains an objective frame.*")
                
        with col_summary:
            st.markdown("#### Metadata Synthesis Summary")
            st.caption(auditor.get("summary", "No factual metadata available."))
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- Database Match Records (Expander Panel) ---
        with st.expander("📂 View Core Assertions & Database Matches", expanded=False):
            st.markdown("#### Claims Isolated & Verified Against OSINT Registry")
            reviews = critic.get("reviews", [])
            
            for idx, r in enumerate(reviews):
                assertion_text = r.get("assertion_text", "")
                assertion_status = r.get("status", "NO_RECORDS")
                sources_found = r.get("sources_found", [])
                discrepancies = r.get("discrepancies", [])
                
                st.markdown(f"**Assertion #{idx+1}:** *\"{assertion_text}\"*")
                
                if assertion_status == "VERIFIED":
                    st.markdown("🟢 **OSINT Match:** Fully Corroborated")
                elif assertion_status in ["UNVERIFIED", "PARTIALLY_VERIFIED"]:
                    st.markdown(f"🟡 **OSINT Match:** {assertion_status}")
                elif assertion_status == "DISPROVED":
                    st.markdown("🔴 **OSINT Match:** Disproved (Significant factual mismatch)")
                else:
                    st.markdown("⚪ **OSINT Match:** Unreferenced (No matched registry listings found)")
                    
                if sources_found:
                    st.markdown(f"- **Reference Archives:** {', '.join(sources_found)}")
                if discrepancies:
                    st.markdown(f"- **Registry Flags:** {', '.join(discrepancies)}")
                    
                st.markdown("---")
                
        st.markdown("</div>", unsafe_allow_html=True)