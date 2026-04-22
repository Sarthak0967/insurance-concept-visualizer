import streamlit as st
import requests
import re

API_URL = "http://localhost:8000/generate"

st.set_page_config(
    page_title="Insurance GenAI Visualizer",
    page_icon="🛡️",
    layout="wide",
)

# All keys that are NOT explanation sections — skip when parsing sections
SKIP_KEYS = {
    "colortheme", "mood", "icons", "visualscene",
    "imagesubject", "imagescene", "imageaction",
    "imagestyle", "imagedetails",
}

def parse_explanation(text: str):
    """
    Extracts Title + Section 1-4 from LLM output.
    Skips all visual brief fields (Image*, ColorTheme etc.)
    """
    title = ""
    sections = []
    current_key = None
    current_lines = []

    def flush():
        nonlocal title
        if not current_key or not current_lines:
            return
        content = " ".join(current_lines).strip()
        content = re.sub(r"\*{1,2}(.*?)\*{1,2}", r"\1", content).strip("-• ").strip()
        if not content:
            return
        if current_key == "title":
            title = content
        elif current_key.startswith("section"):
            num = current_key.replace("section", "").strip()
            sections.append((f"Section {num}", content))

    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        clean = re.sub(r"\*{1,2}(.*?)\*{1,2}", r"\1", line).strip()
        m = re.match(r"^([A-Za-z0-9 _]+?)\s*:\s*(.*)", clean)
        if m:
            key_raw    = m.group(1).strip().lower().replace(" ", "")
            inline_val = m.group(2).strip()

            if key_raw in SKIP_KEYS:
                flush(); current_key = "skip"; current_lines = []; continue
            if key_raw == "title":
                flush(); current_key = "title"
                current_lines = [inline_val] if inline_val else []; continue
            sec_m = re.match(r"^section(\d)$", key_raw)
            if sec_m:
                flush(); current_key = f"section{sec_m.group(1)}"
                current_lines = [inline_val] if inline_val else []; continue
            flush(); current_key = "skip"; current_lines = []; continue

        if current_key and current_key != "skip":
            current_lines.append(clean.lstrip("-• ").strip())

    flush()
    return title, sections


# ── Page header ──────────────────────────────────────────────────────────────
st.markdown("""
    <h1 style='text-align:center;color:#0f3d8c;'>
        🛡️ Insurance Concept Visualizer
    </h1>
    <p style='text-align:center;color:#555;font-size:16px;'>
        Powered by Groq LLaMA 3.3 · Multimodal GenAI
    </p>
    <hr/>""",
    unsafe_allow_html=True)

# ── Quick example buttons ─────────────────────────────────────────────────────
EXAMPLES = [
    "Risk Pooling", "Subrogation", "Adverse Selection",
    "Moral Hazard", "Reinsurance", "Underwriting",
]
st.markdown("**Quick examples:**")
for col, ex in zip(st.columns(len(EXAMPLES)), EXAMPLES):
    if col.button(ex, use_container_width=True):
        st.session_state["concept_input"] = ex

# ── Input ─────────────────────────────────────────────────────────────────────
concept = st.text_input(
    "Enter an Insurance Concept",
    placeholder="e.g. Risk Pooling, Subrogation, Adverse Selection…",
    key="concept_input",
)
generate_btn = st.button(
    "🎨 Generate", type="primary", use_container_width=True
)

# ── Generate ──────────────────────────────────────────────────────────────────
if generate_btn:
    if not concept.strip():
        st.warning("⚠️ Please enter an insurance concept.")
    else:
        with st.spinner("Generating — LLM writing explanation + visual brief, then creating image…"):
            try:
                response = requests.post(
                    API_URL,
                    json={"concept": concept.strip()},
                    timeout=180,
                )

                if response.status_code == 200:
                    data        = response.json()
                    raw         = data["explanation"]
                    visual_meta = data.get("visual_meta", {})
                    title, sections = parse_explanation(raw)

                    st.success("✅ Done!")
                    st.markdown("---")

                    # ── Layout: left = text, right = image ────────────────
                    col1, col2 = st.columns([1, 1], gap="large")

                    with col1:
                        # Concept title badge
                        st.markdown(f"""
                            <div style="
                                background: linear-gradient(135deg, #0f3d8c, #1a6fd4);
                                color: white;
                                border-radius: 12px;
                                padding: 16px 24px;
                                margin-bottom: 20px;
                                text-align: center;
                            ">
                                <div style="font-size:12px;opacity:0.75;margin-bottom:4px;">
                                    Insurance Concept
                                </div>
                                <div style="font-size:22px;font-weight:700;">
                                    {title or concept.strip()}
                                </div>
                            </div>""",
                            unsafe_allow_html=True,
                        )

                        # Explanation sections
                        if sections:
                            COLORS = [
                                ("#e8f0fc", "#1450a0", "#0f3d8c"),
                                ("#e4f5ef", "#0f6e56", "#0a5240"),
                                ("#fdf0eb", "#993c1d", "#7a2e14"),
                                ("#f0effe", "#533ab7", "#3c2d8c"),
                            ]
                            ICONS = ["🛡️", "📋", "💡", "🔗"]
                            for i, (lbl, txt) in enumerate(sections):
                                bg, border, tx = COLORS[i % len(COLORS)]
                                icon = ICONS[i % len(ICONS)]
                                st.markdown(f"""
                                    <div style="
                                        background:{bg};
                                        border-left:5px solid {border};
                                        border-radius:10px;
                                        padding:14px 18px;
                                        margin-bottom:12px;
                                    ">
                                        <div style="
                                            display:flex;align-items:center;
                                            margin-bottom:8px;
                                        ">
                                            <span style="
                                                background:{border};color:white;
                                                border-radius:6px;padding:2px 10px;
                                                font-size:11px;font-weight:700;
                                                letter-spacing:0.5px;margin-right:8px;
                                            ">{lbl.upper()}</span>
                                            <span style="font-size:15px;">{icon}</span>
                                        </div>
                                        <p style="
                                            color:{tx};font-size:14px;
                                            font-weight:500;line-height:1.6;margin:0;
                                        ">{txt}</p>
                                    </div>""",
                                    unsafe_allow_html=True,
                                )
                        else:
                            st.info("No explanation sections parsed.")

                        # Visual brief — what the LLM told the image model
                        if visual_meta and any(visual_meta.values()):
                            with st.expander("🎨 Visual brief sent to image model", expanded=False):
                                fields = [
                                    ("Subject",  "image_subject"),
                                    ("Scene",    "image_scene"),
                                    ("Action",   "image_action"),
                                    ("Style",    "image_style"),
                                    ("Details",  "image_details"),
                                    ("Color",    "color_theme"),
                                ]
                                for label, key in fields:
                                    val = visual_meta.get(key, "")
                                    if val:
                                        st.markdown(f"**{label}:** {val}")

                    with col2:
                        st.markdown("**AI-generated visualization**")
                        st.image(data["image"], use_column_width=True)
                        st.caption(
                            f"Image guided by LLM visual brief · concept: {concept.strip()}"
                        )

                else:
                    st.error(
                        f"❌ API Error {response.status_code}: "
                        f"{response.json().get('detail', response.text)}"
                    )

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot reach backend. Make sure it's running: "
                         "`uvicorn main:app --reload`")
            except requests.exceptions.Timeout:
                st.error("❌ Request timed out.")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")