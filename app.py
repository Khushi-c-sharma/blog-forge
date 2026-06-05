from __future__ import annotations

import json
import os
import re
import zipfile
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Optional, List, Iterator, Tuple

import pandas as pd
import streamlit as st

# -----------------------------
# Import your compiled LangGraph app
# -----------------------------
from bwa_backend import app

# ─────────────────────────────────────────────
# CSS — Portfolio-grade editorial dark theme
# ─────────────────────────────────────────────
PORTFOLIO_CSS = """
<style>
/* ── Google Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@300;400;500&family=Syne:wght@400;500;600;700;800&display=swap');

/* ── Root tokens ── */
:root {
  --ink:        #0d0d0e;
  --ink-2:      #1a1a1e;
  --ink-3:      #26262c;
  --rule:       #2e2e36;
  --muted:      #5a5a6e;
  --ghost:      #8888a0;
  --paper:      #f4f1eb;
  --paper-2:    #ece8df;
  --accent:     #e8622a;
  --accent-dim: #b84c1e;
  --accent-glow:rgba(232,98,42,.18);
  --teal:       #2dd4bf;
  --radius:     4px;
  --font-head:  'DM Serif Display', Georgia, serif;
  --font-ui:    'Syne', sans-serif;
  --font-mono:  'DM Mono', 'Fira Code', monospace;
}

/* ── Global reset ── */
html, body, [data-testid="stApp"] {
  background: var(--ink) !important;
  color: var(--paper) !important;
  font-family: var(--font-ui) !important;
}

/* ── Hide default Streamlit chrome ── */
#MainMenu, footer, [data-testid="stHeader"] { display:none !important; }
[data-testid="stSidebar"] > div:first-child { padding-top: 1.5rem !important; }
.block-container { padding-top: 2.5rem !important; padding-bottom: 3rem !important; }

/* ─────── SIDEBAR ─────── */
[data-testid="stSidebar"] {
  background: var(--ink-2) !important;
  border-right: 1px solid var(--rule) !important;
}
[data-testid="stSidebar"] * { font-family: var(--font-ui) !important; }

/* Sidebar wordmark */
.sidebar-brand {
  font-family: var(--font-head) !important;
  font-size: 1.55rem;
  color: var(--paper);
  letter-spacing: -.01em;
  margin-bottom: .2rem;
  display: flex;
  align-items: center;
  gap: .45rem;
}
.sidebar-brand span.dot {
  display: inline-block;
  width: 8px; height: 8px;
  background: var(--accent);
  border-radius: 50%;
  margin-bottom: 2px;
}
.sidebar-eyebrow {
  font-size: .65rem;
  font-weight: 600;
  letter-spacing: .18em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 1.4rem;
}

/* Labels */
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stTextArea label,
[data-testid="stSidebar"] .stDateInput label {
  font-size: .72rem !important;
  font-weight: 600 !important;
  letter-spacing: .12em !important;
  text-transform: uppercase !important;
  color: var(--ghost) !important;
  margin-bottom: .3rem !important;
}

/* Text area */
[data-testid="stSidebar"] textarea {
  background: var(--ink-3) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--paper) !important;
  font-family: var(--font-ui) !important;
  font-size: .9rem !important;
  transition: border-color .2s;
}
[data-testid="stSidebar"] textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px var(--accent-glow) !important;
}

/* Date input */
[data-testid="stSidebar"] input[type="text"] {
  background: var(--ink-3) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--paper) !important;
  font-family: var(--font-mono) !important;
  font-size: .82rem !important;
}

/* Primary button */
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] button[kind="primary"] {
  background: var(--accent) !important;
  border: none !important;
  border-radius: var(--radius) !important;
  color: #fff !important;
  font-family: var(--font-ui) !important;
  font-weight: 700 !important;
  font-size: .82rem !important;
  letter-spacing: .1em !important;
  text-transform: uppercase !important;
  padding: .65rem 1.2rem !important;
  width: 100% !important;
  transition: background .2s, transform .12s;
  cursor: pointer;
}
[data-testid="stSidebar"] button[kind="primary"]:hover {
  background: var(--accent-dim) !important;
  transform: translateY(-1px);
}

/* Secondary sidebar buttons */
[data-testid="stSidebar"] .stButton > button:not([kind="primary"]) {
  background: transparent !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--ghost) !important;
  font-family: var(--font-ui) !important;
  font-size: .78rem !important;
  letter-spacing: .08em !important;
  width: 100% !important;
  transition: border-color .2s, color .2s;
}
[data-testid="stSidebar"] .stButton > button:not([kind="primary"]):hover {
  border-color: var(--accent) !important;
  color: var(--paper) !important;
}

/* Divider */
[data-testid="stSidebar"] hr {
  border-color: var(--rule) !important;
  margin: 1.2rem 0 !important;
}

/* Past blogs radio */
[data-testid="stSidebar"] .stRadio label {
  font-size: .8rem !important;
  color: var(--paper) !important;
  letter-spacing: 0 !important;
  text-transform: none !important;
  font-weight: 400 !important;
  line-height: 1.45;
}
[data-testid="stSidebar"] .stRadio [role="radiogroup"] {
  gap: .2rem !important;
}

/* ─────── MAIN AREA ─────── */

/* Page header */
.page-header {
  margin-bottom: 2.5rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--rule);
}
.page-header h1 {
  font-family: var(--font-head) !important;
  font-size: clamp(2.2rem, 5vw, 3.4rem);
  font-weight: 400;
  color: var(--paper);
  line-height: 1.08;
  letter-spacing: -.02em;
  margin: 0 0 .35rem !important;
}
.page-header h1 em {
  color: var(--accent);
  font-style: italic;
}
.page-header .sub {
  font-size: .72rem;
  font-weight: 600;
  letter-spacing: .2em;
  text-transform: uppercase;
  color: var(--muted);
}

/* ─────── TABS ─────── */
.stTabs [data-baseweb="tab-list"] {
  background: transparent !important;
  border-bottom: 1px solid var(--rule) !important;
  gap: 0 !important;
  padding: 0 !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  border: none !important;
  border-bottom: 2px solid transparent !important;
  color: var(--muted) !important;
  font-family: var(--font-ui) !important;
  font-size: .72rem !important;
  font-weight: 600 !important;
  letter-spacing: .15em !important;
  text-transform: uppercase !important;
  padding: .7rem 1.4rem !important;
  margin-bottom: -1px !important;
  transition: color .18s, border-color .18s !important;
  border-radius: 0 !important;
}
.stTabs [data-baseweb="tab"]:hover {
  color: var(--paper) !important;
}
.stTabs [aria-selected="true"] {
  color: var(--accent) !important;
  border-bottom-color: var(--accent) !important;
}
.stTabs [data-baseweb="tab-panel"] {
  padding: 2rem 0 0 !important;
}

/* ─────── SECTION LABELS ─────── */
.section-label {
  font-size: .68rem;
  font-weight: 700;
  letter-spacing: .22em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  gap: .5rem;
}
.section-label::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--rule);
}

/* ─────── CARDS / CONTAINERS ─────── */
.metric-card {
  background: var(--ink-2);
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  padding: 1.2rem 1.4rem;
  position: relative;
  overflow: hidden;
}
.metric-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0;
  width: 3px; height: 100%;
  background: var(--accent);
}
.metric-card .mc-label {
  font-size: .65rem;
  font-weight: 700;
  letter-spacing: .18em;
  text-transform: uppercase;
  color: var(--ghost);
  margin-bottom: .3rem;
}
.metric-card .mc-value {
  font-family: var(--font-head);
  font-size: 2rem;
  color: var(--paper);
  line-height: 1;
}
.metric-card .mc-sub {
  font-size: .72rem;
  color: var(--muted);
  margin-top: .25rem;
}

/* ─────── PLAN TABLE ─────── */
.plan-title {
  font-family: var(--font-head);
  font-size: 1.9rem;
  color: var(--paper);
  margin: 0 0 .5rem;
  letter-spacing: -.015em;
}
.plan-meta {
  display: flex;
  gap: 1.5rem;
  flex-wrap: wrap;
  margin-bottom: 1.8rem;
}
.plan-meta-pill {
  font-size: .7rem;
  font-weight: 600;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--ghost);
  background: var(--ink-3);
  border: 1px solid var(--rule);
  border-radius: 2rem;
  padding: .25rem .75rem;
}
.plan-meta-pill span {
  color: var(--paper);
  margin-left: .3rem;
}

/* Dataframe overrides */
[data-testid="stDataFrame"] {
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  overflow: hidden !important;
}
[data-testid="stDataFrame"] th {
  background: var(--ink-3) !important;
  color: var(--ghost) !important;
  font-family: var(--font-ui) !important;
  font-size: .68rem !important;
  font-weight: 700 !important;
  letter-spacing: .14em !important;
  text-transform: uppercase !important;
  border-bottom: 1px solid var(--rule) !important;
}
[data-testid="stDataFrame"] td {
  background: var(--ink-2) !important;
  color: var(--paper) !important;
  font-family: var(--font-ui) !important;
  font-size: .84rem !important;
  border-bottom: 1px solid var(--rule) !important;
}

/* ─────── STATUS / ALERTS ─────── */
.stStatus {
  background: var(--ink-2) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
}
.stAlert, [data-testid="stAlert"] {
  background: var(--ink-3) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--paper) !important;
}

/* HITL interrupt callout */
.hitl-banner {
  background: linear-gradient(135deg, var(--ink-3) 0%, rgba(232,98,42,.08) 100%);
  border: 1px solid var(--accent);
  border-radius: var(--radius);
  padding: 1.4rem 1.6rem;
  margin: 1.5rem 0;
  display: flex;
  align-items: flex-start;
  gap: 1rem;
}
.hitl-banner .hitl-icon {
  font-size: 1.5rem;
  line-height: 1;
  flex-shrink: 0;
  margin-top: .1rem;
}
.hitl-banner .hitl-head {
  font-size: .72rem;
  font-weight: 700;
  letter-spacing: .18em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: .3rem;
}
.hitl-banner .hitl-body {
  font-size: .88rem;
  color: var(--ghost);
  line-height: 1.55;
}

/* ─────── MARKDOWN PREVIEW ─────── */
.markdown-preview {
  max-width: 760px;
  margin: 0 auto;
}
.markdown-preview h1 {
  font-family: var(--font-head) !important;
  font-size: 2.4rem !important;
  font-weight: 400 !important;
  letter-spacing: -.02em !important;
  color: var(--paper) !important;
  line-height: 1.15 !important;
  margin-bottom: .6rem !important;
}
.markdown-preview h2 {
  font-family: var(--font-head) !important;
  font-size: 1.55rem !important;
  color: var(--paper) !important;
  border-bottom: 1px solid var(--rule) !important;
  padding-bottom: .4rem !important;
  margin-top: 2.2rem !important;
}
.markdown-preview h3 {
  font-family: var(--font-ui) !important;
  font-size: .78rem !important;
  font-weight: 700 !important;
  letter-spacing: .2em !important;
  text-transform: uppercase !important;
  color: var(--accent) !important;
  margin-top: 1.8rem !important;
}
.markdown-preview p {
  color: var(--paper-2) !important;
  line-height: 1.78 !important;
  font-size: .95rem !important;
}
.markdown-preview code {
  font-family: var(--font-mono) !important;
  font-size: .82rem !important;
  background: var(--ink-3) !important;
  border: 1px solid var(--rule) !important;
  border-radius: 3px !important;
  padding: .1em .4em !important;
  color: var(--teal) !important;
}
.markdown-preview pre code {
  display: block !important;
  padding: 1.1rem 1.3rem !important;
  overflow-x: auto !important;
  line-height: 1.65 !important;
}
.markdown-preview blockquote {
  border-left: 3px solid var(--accent) !important;
  padding-left: 1.1rem !important;
  color: var(--ghost) !important;
  font-style: italic !important;
  margin: 1.4rem 0 !important;
}

/* ─────── DOWNLOAD BUTTONS ─────── */
.stDownloadButton > button {
  background: transparent !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--ghost) !important;
  font-family: var(--font-ui) !important;
  font-size: .75rem !important;
  font-weight: 600 !important;
  letter-spacing: .1em !important;
  text-transform: uppercase !important;
  transition: border-color .2s, color .2s, background .2s !important;
}
.stDownloadButton > button:hover {
  border-color: var(--accent) !important;
  color: var(--paper) !important;
  background: var(--accent-glow) !important;
}

/* ─────── EXPANDER ─────── */
.streamlit-expanderHeader {
  background: var(--ink-3) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--ghost) !important;
  font-family: var(--font-ui) !important;
  font-size: .75rem !important;
  font-weight: 600 !important;
  letter-spacing: .12em !important;
  text-transform: uppercase !important;
}

/* ─────── LOG AREA ─────── */
.log-textarea textarea {
  background: var(--ink-2) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
  color: var(--muted) !important;
  font-family: var(--font-mono) !important;
  font-size: .73rem !important;
  line-height: 1.7 !important;
}

/* ─────── SPINNER ─────── */
.stSpinner > div { border-top-color: var(--accent) !important; }

/* ─────── IMAGE DISPLAY ─────── */
.stImage {
  border-radius: var(--radius) !important;
  overflow: hidden !important;
  border: 1px solid var(--rule) !important;
}

/* ─────── CAPTION ─────── */
.stImage figcaption {
  font-family: var(--font-mono) !important;
  font-size: .7rem !important;
  color: var(--muted) !important;
  margin-top: .4rem !important;
  letter-spacing: .04em !important;
}

/* ─────── EVIDENCE / DATAFRAME ROWS ─────── */
[data-testid="stDataFrame"] tr:hover td {
  background: var(--ink-3) !important;
}

/* ─────── JSON VIEWER ─────── */
.stJson {
  background: var(--ink-2) !important;
  border: 1px solid var(--rule) !important;
  border-radius: var(--radius) !important;
}

/* ─────── PROGRESS / STATUS TEXT ─────── */
.node-badge {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  font-family: var(--font-mono);
  font-size: .75rem;
  color: var(--teal);
  background: rgba(45,212,191,.07);
  border: 1px solid rgba(45,212,191,.2);
  border-radius: 2rem;
  padding: .25rem .8rem;
  margin: .25rem 0;
}
.node-badge::before {
  content: '';
  width: 6px; height: 6px;
  background: var(--teal);
  border-radius: 50%;
  animation: pulse 1.4s ease-in-out infinite;
}
@keyframes pulse {
  0%,100% { opacity: 1; }
  50%      { opacity: .3; }
}

/* ─────── EMPTY STATE ─────── */
.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  color: var(--muted);
}
.empty-state .es-icon {
  font-size: 2.8rem;
  margin-bottom: 1rem;
  opacity: .4;
}
.empty-state .es-head {
  font-family: var(--font-head);
  font-size: 1.4rem;
  color: var(--ghost);
  margin-bottom: .5rem;
}
.empty-state .es-body {
  font-size: .84rem;
  line-height: 1.6;
  max-width: 360px;
  margin: 0 auto;
}

/* ─────── SCROLLBAR ─────── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--ink-2); }
::-webkit-scrollbar-thumb { background: var(--ink-3); border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: var(--muted); }
</style>
"""

# ─────────────────────────────────────────────
# Helpers (unchanged logic, clean signatures)
# ─────────────────────────────────────────────


def safe_slug(title: str) -> str:
    s = title.strip().lower()
    s = re.sub(r"[^a-z0-9 _-]+", "", s)
    s = re.sub(r"\s+", "_", s).strip("_")
    return s or "blog"


def bundle_zip(md_text: str, md_filename: str, images_dir: Path) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(md_filename, md_text.encode("utf-8"))
        if images_dir.exists() and images_dir.is_dir():
            for p in images_dir.rglob("*"):
                if p.is_file():
                    z.write(p, arcname=str(p))
    return buf.getvalue()


def images_zip(images_dir: Path) -> Optional[bytes]:
    if not images_dir.exists() or not images_dir.is_dir():
        return None
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in images_dir.rglob("*"):
            if p.is_file():
                z.write(p, arcname=str(p))
    return buf.getvalue()


def try_stream(
    graph_app,
    inputs: Dict[str, Any],
    config: Dict[str, Any],
) -> Iterator[Tuple[str, Any]]:
    """
    Stream graph progress, yielding ("updates"|"values", step) tuples while
    running, then ("final", state_dict) once complete.

    The final state is captured from the stream itself — we never call invoke()
    again, which would (a) re-run the entire graph and (b) fail when a
    checkpointer is present without being given the same config.

    Interrupt payloads (HITL) are surfaced as ("interrupt", value) tuples so
    the caller can persist the thread and show the approval UI.
    """
    # ── Attempt 1: stream_mode="updates" ──────────────────────────────────
    try:
        accumulated: Dict[str, Any] = {}
        interrupted = False
        for step in graph_app.stream(inputs, config=config, stream_mode="updates"):
            # LangGraph signals interrupts as {"__interrupt__": (<Interrupt>,)}
            if "__interrupt__" in step:
                interrupted = True
                yield ("interrupt", step["__interrupt__"])
                # Yield whatever accumulated state we have so the caller can
                # display the plan before the human approves.
                yield ("final", accumulated)
                return
            yield ("updates", step)
            # Merge every node's output into accumulated state for "final"
            for node_state in step.values():
                if isinstance(node_state, dict):
                    accumulated.update(node_state)
        
        # Always fetch the complete state from the checkpointer to ensure we have
        # all variables (plan, evidence, etc) even if they were computed before an interrupt.
        final_state = graph_app.get_state(config).values
        yield ("final", final_state)
        return
    except Exception:
        pass

    # ── Attempt 2: stream_mode="values" ───────────────────────────────────
    try:
        last_values: Dict[str, Any] = {}
        for step in graph_app.stream(inputs, config=config, stream_mode="values"):
            if "__interrupt__" in step:
                yield ("interrupt", step["__interrupt__"])
                yield ("final", last_values)
                return
            yield ("values", step)
            if isinstance(step, dict):
                last_values = step
        
        final_state = graph_app.get_state(config).values
        yield ("final", final_state)
        return
    except Exception:
        pass

    # ── Fallback: plain invoke ─────────────────────────────────────────────
    out = graph_app.invoke(inputs, config=config)
    final_state = graph_app.get_state(config).values
    yield ("final", final_state if final_state else (out if isinstance(out, dict) else {}))


def extract_latest_state(
    current_state: Dict[str, Any], step_payload: Any
) -> Dict[str, Any]:
    if isinstance(step_payload, dict):
        if len(step_payload) == 1 and isinstance(
            next(iter(step_payload.values())), dict
        ):
            inner = next(iter(step_payload.values()))
            current_state.update(inner)
        else:
            current_state.update(step_payload)
    return current_state


# ── Markdown renderer that supports local images ──
_MD_IMG_RE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<src>[^)]+)\)")
_CAPTION_LINE_RE = re.compile(r"^\*(?P<cap>.+)\*$")


def _resolve_image_path(src: str) -> Path:
    src = src.strip().lstrip("./")
    return Path(src).resolve()


def render_markdown_with_local_images(md: str):
    matches = list(_MD_IMG_RE.finditer(md))
    if not matches:
        st.markdown(md, unsafe_allow_html=False)
        return

    parts: List[Tuple[str, str]] = []
    last = 0
    for m in matches:
        before = md[last : m.start()]
        if before:
            parts.append(("md", before))
        alt = (m.group("alt") or "").strip()
        src = (m.group("src") or "").strip()
        parts.append(("img", f"{alt}|||{src}"))
        last = m.end()
    tail = md[last:]
    if tail:
        parts.append(("md", tail))

    i = 0
    while i < len(parts):
        kind, payload = parts[i]
        if kind == "md":
            st.markdown(payload, unsafe_allow_html=False)
            i += 1
            continue
        alt, src = payload.split("|||", 1)
        caption = None
        if i + 1 < len(parts) and parts[i + 1][0] == "md":
            nxt = parts[i + 1][1].lstrip()
            if nxt.strip():
                first_line = nxt.splitlines()[0].strip()
                mcap = _CAPTION_LINE_RE.match(first_line)
                if mcap:
                    caption = mcap.group("cap").strip()
                    rest = "\n".join(nxt.splitlines()[1:])
                    parts[i + 1] = ("md", rest)
        if src.startswith("http://") or src.startswith("https://"):
            st.image(src, caption=caption or (alt or None), use_container_width=True)
        else:
            img_path = _resolve_image_path(src)
            if img_path.exists():
                st.image(
                    str(img_path),
                    caption=caption or (alt or None),
                    use_container_width=True,
                )
            else:
                st.warning(f"Image not found: `{src}` (looked for `{img_path}`)")
        i += 1


# ── Past blogs helpers ──
def list_past_blogs() -> List[Path]:
    cwd = Path(".")
    files = [p for p in cwd.glob("*.md") if p.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files


def read_md_file(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def extract_title_from_md(md: str, fallback: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            t = line[2:].strip()
            return t or fallback
    return fallback


# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="BlogForge — AI Writing Agent",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(PORTFOLIO_CSS, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">BlogForge <span class="dot"></span></div>
        <div class="sidebar-eyebrow">AI Writing Agent · LangGraph</div>
        """,
        unsafe_allow_html=True,
    )

    topic = st.text_area(
        "Topic",
        height=130,
        placeholder="e.g. How Mixture-of-Experts models are reshaping LLM efficiency in 2025…",
        help="Describe the blog topic. Be as specific or broad as you like.",
    )
    as_of = st.date_input("As-of date", value=date.today())
    run_btn = st.button("🚀 Generate Blog", type="primary")

    st.divider()

    st.markdown('<div class="section-label">Past Blogs</div>', unsafe_allow_html=True)

    past_files = list_past_blogs()
    if not past_files:
        st.caption("No saved blogs found (*.md in current folder).")
        selected_md_file = None
    else:
        options: List[str] = []
        file_by_label: Dict[str, Path] = {}
        for p in past_files[:50]:
            try:
                md_text = read_md_file(p)
                title = extract_title_from_md(md_text, p.stem)
            except Exception:
                title = p.stem
            label = f"{title}  ·  {p.name}"
            options.append(label)
            file_by_label[label] = p

        selected_label = st.radio(
            "Select a blog",
            options=options,
            index=0,
            label_visibility="collapsed",
        )
        selected_md_file = file_by_label.get(selected_label)

        if st.button("📂 Load Selected Blog"):
            if selected_md_file:
                md_text = read_md_file(selected_md_file)
                st.session_state["last_out"] = {
                    "plan": None,
                    "evidence": [],
                    "image_specs": [],
                    "final": md_text,
                }
                st.session_state["topic_prefill"] = extract_title_from_md(
                    md_text, selected_md_file.stem
                )


# ─────────────────────────────────────────────
# Main area — Page header
# ─────────────────────────────────────────────
st.markdown(
    """
    <div class="page-header">
      <div class="sub">Agentic Content Studio</div>
      <h1>Write <em>brilliantly,</em><br>research deeply.</h1>
    </div>
    """,
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────
# Session state bootstrap
# ─────────────────────────────────────────────
import uuid as _uuid

_SS_DEFAULTS: Dict[str, Any] = {
    "last_out": None,
    "logs": [],
    # thread_id: one UUID per generation run, persisted across Streamlit reruns
    # so the checkpointer can resume the same thread after a HITL interrupt.
    "thread_id": None,
    # When True, the graph is paused at the HITL breakpoint and is waiting for
    # the user to approve the plan before the worker fan-out begins.
    "hitl_pending": False,
    # Stash the original inputs so we can resume without re-entering the topic.
    "hitl_inputs": None,
}
for _k, _v in _SS_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ─────────────────────────────────────────────
# Shared helpers
# ─────────────────────────────────────────────
logs: List[str] = []


def log(msg: str):
    logs.append(msg)


def _make_config(thread_id: str) -> Dict[str, Any]:
    """Build the LangGraph config dict required by a checkpointer."""
    return {"configurable": {"thread_id": thread_id}}


def _run_stream(graph_app, inputs: Optional[Dict[str, Any]], config: Dict[str, Any]):
    """
    Drive the streaming loop, update session state, and render live progress.
    `inputs` is None when resuming a paused thread (HITL resume path).
    """
    hitl_placeholder = st.empty()
    status = st.status("Running graph…", expanded=True)
    # We track current_state to extract key variables if needed,
    # but we no longer dump raw JSON to the UI for a cleaner user experience.
    current_state: Dict[str, Any] = {}
    last_node = None

    for kind, payload in try_stream(graph_app, inputs, config):
        if kind in ("updates", "values"):
            # 1. Update UI with the active node execution
            node_name = None
            if (
                isinstance(payload, dict)
                and len(payload) == 1
                and isinstance(next(iter(payload.values())), dict)
            ):
                node_name = next(iter(payload.keys()))

            if node_name and node_name != last_node:
                status.write(f'<div class="node-badge">➡ {node_name}</div>')
                last_node = node_name

            current_state = extract_latest_state(current_state, payload)
            log(f"[{kind}] {json.dumps(payload, default=str)[:1200]}")

        elif kind == "interrupt":
            # Graph hit interrupt_before=["worker"] — pause for human review.
            log(f"[interrupt] {json.dumps(payload, default=str)[:400]}")
            st.session_state["hitl_pending"] = True
            status.update(
                label="⏸ Paused — review the plan, then approve",
                state="running",
                expanded=False,
            )
            hitl_placeholder.markdown(
                """
                <div class="hitl-banner">
                  <div class="hitl-icon">⏸</div>
                  <div>
                    <div class="hitl-head">Human-in-the-Loop checkpoint</div>
                    <div class="hitl-body">
                      The graph has paused before dispatching parallel writing workers.
                      Review the plan in the <strong>Plan</strong> tab, then click
                      <strong>Approve &amp; Continue</strong> below.
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            # Don't break — try_stream will still yield ("final", partial_state)
            # which we catch below so the Plan tab renders immediately.

        elif kind == "final":
            st.session_state["last_out"] = payload
            if not st.session_state["hitl_pending"]:
                status.update(
                    label="✅ Generation complete",
                    state="complete",
                    expanded=False,
                )
                hitl_placeholder.empty()
            log("[final] received final state")

    if logs:
        st.session_state["logs"].extend(logs)


# ─────────────────────────────────────────────
# Run graph — new generation
# ─────────────────────────────────────────────
if run_btn:
    if not topic.strip():
        st.warning("Please enter a topic first.")
        st.stop()

    # Fresh thread for every new generation run
    thread_id = str(_uuid.uuid4())
    st.session_state["thread_id"] = thread_id
    st.session_state["hitl_pending"] = False
    st.session_state["last_out"] = None

    inputs: Dict[str, Any] = {
        "topic": topic.strip(),
        "mode": "",
        "needs_research": False,
        "queries": [],
        "evidence": [],
        "plan": None,
        "as_of": as_of.isoformat(),
        "recency_days": 7,
        "sections": [],
        "merged_md": "",
        "md_with_placeholders": "",
        "image_specs": [],
        "final": "",
    }
    # Persist inputs in case we need to re-display them after a page rerun
    st.session_state["hitl_inputs"] = inputs

    _run_stream(app, inputs, _make_config(thread_id))


# ─────────────────────────────────────────────
# HITL: Approve & continue (rendered every rerun when paused)
# ─────────────────────────────────────────────
if st.session_state["hitl_pending"]:
    st.markdown(
        """
        <div class="hitl-banner">
          <div class="hitl-icon">⏸</div>
          <div>
            <div class="hitl-head">Awaiting your approval</div>
            <div class="hitl-body">
              Review the plan in the <strong>Plan</strong> tab below,
              then click <strong>Approve &amp; Continue</strong> to start
              the parallel writing workers.
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_approve, col_edit, _ = st.columns([1.3, 1.3, 5])
    with col_approve:
        if st.button("✅ Approve & Continue", type="primary"):
            st.session_state["hitl_pending"] = False
            thread_id = st.session_state["thread_id"]
            config = _make_config(thread_id)
            # Resume the paused thread by passing None as inputs — the
            # checkpointer replays from the saved checkpoint.
            _run_stream(app, None, config)
            st.rerun()
    with col_edit:
        if st.button("✏️ Edit Plan"):
            st.info(
                "Modify the plan JSON in the Plan tab → Raw task JSON, then approve."
            )


# ─────────────────────────────────────────────
# Render result
# ─────────────────────────────────────────────
out = st.session_state.get("last_out")

if not out:
    # Empty state
    st.markdown(
        """
        <div class="empty-state">
          <div class="es-icon">✍️</div>
          <div class="es-head">Nothing generated yet</div>
          <div class="es-body">
            Enter a topic in the sidebar and click <strong>Generate Blog</strong>
            to kick off the agent pipeline.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    tab_plan, tab_evidence, tab_preview, tab_images, tab_logs = st.tabs(
        [
            "  🧩  Plan  ",
            "  🔎  Evidence  ",
            "  📝  Preview  ",
            "  🖼️  Images  ",
            "  🧾  Logs  ",
        ]
    )

    # ── Plan ──────────────────────────────────────────────
    with tab_plan:
        plan_obj = out.get("plan")
        if not plan_obj:
            st.markdown(
                """
                <div class="empty-state">
                  <div class="es-icon">🧩</div>
                  <div class="es-head">No plan available</div>
                  <div class="es-body">Load a newly generated blog or run the agent to see the plan.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            if hasattr(plan_obj, "model_dump"):
                plan_dict = plan_obj.model_dump()
            elif isinstance(plan_obj, dict):
                plan_dict = plan_obj
            else:
                plan_dict = json.loads(json.dumps(plan_obj, default=str))

            blog_title = plan_dict.get("blog_title", "Untitled")
            audience = plan_dict.get("audience", "—")
            tone = plan_dict.get("tone", "—")
            blog_kind = plan_dict.get("blog_kind", "—")
            tasks = plan_dict.get("tasks", [])

            # Title + meta pills
            st.markdown(
                f"""
                <div class="plan-title">{blog_title}</div>
                <div class="plan-meta">
                  <div class="plan-meta-pill">Audience <span>{audience}</span></div>
                  <div class="plan-meta-pill">Tone <span>{tone}</span></div>
                  <div class="plan-meta-pill">Kind <span>{blog_kind}</span></div>
                  <div class="plan-meta-pill">Tasks <span>{len(tasks)}</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Metrics row
            research_tasks = sum(1 for t in tasks if t.get("requires_research"))
            code_tasks = sum(1 for t in tasks if t.get("requires_code"))
            total_words = sum(t.get("target_words", 0) for t in tasks)

            c1, c2, c3, c4 = st.columns(4)
            for col, label, value, sub in [
                (c1, "Total tasks", len(tasks), "writing workers"),
                (c2, "Est. words", f"{total_words:,}", "across all sections"),
                (c3, "Research tasks", research_tasks, "need web search"),
                (c4, "Code sections", code_tasks, "include code blocks"),
            ]:
                col.markdown(
                    f"""
                    <div class="metric-card">
                      <div class="mc-label">{label}</div>
                      <div class="mc-value">{value}</div>
                      <div class="mc-sub">{sub}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(
                '<div class="section-label">Task Breakdown</div>',
                unsafe_allow_html=True,
            )

            if tasks:
                df = pd.DataFrame(
                    [
                        {
                            "#": t.get("id"),
                            "Section": t.get("title"),
                            "Words": t.get("target_words"),
                            "Research": "✓" if t.get("requires_research") else "",
                            "Citations": "✓" if t.get("requires_citations") else "",
                            "Code": "✓" if t.get("requires_code") else "",
                            "Tags": ", ".join(t.get("tags") or []),
                        }
                        for t in tasks
                    ]
                ).sort_values("#")
                st.dataframe(df, use_container_width=True, hide_index=True)

                with st.expander("📋 Raw task JSON"):
                    st.json(tasks)

    # ── Evidence ──────────────────────────────────────────
    with tab_evidence:
        evidence = out.get("evidence") or []
        if not evidence:
            st.markdown(
                """
                <div class="empty-state">
                  <div class="es-icon">🔎</div>
                  <div class="es-head">No evidence</div>
                  <div class="es-body">
                    The agent ran in closed-book mode, or no Tavily results were returned.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="section-label">Web Sources</div>', unsafe_allow_html=True
            )

            rows = []
            for e in evidence:
                if hasattr(e, "model_dump"):
                    e = e.model_dump()
                rows.append(
                    {
                        "Title": e.get("title"),
                        "Published": e.get("published_at"),
                        "Source": e.get("source"),
                        "URL": e.get("url"),
                    }
                )
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Summary stat
            st.markdown(
                f'<p style="font-size:.8rem;color:var(--muted);margin-top:.8rem;">'
                f'{len(rows)} source{"s" if len(rows) != 1 else ""} retrieved</p>',
                unsafe_allow_html=True,
            )

    # ── Preview ───────────────────────────────────────────
    with tab_preview:
        final_md = out.get("final") or ""
        if not final_md:
            st.markdown(
                """
                <div class="empty-state">
                  <div class="es-icon">📝</div>
                  <div class="es-head">No content yet</div>
                  <div class="es-body">Run the agent to generate a blog.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # Get blog title for download
            plan_obj = out.get("plan")
            if hasattr(plan_obj, "blog_title"):
                blog_title = plan_obj.blog_title
            elif isinstance(plan_obj, dict):
                blog_title = plan_obj.get("blog_title", "blog")
            else:
                blog_title = extract_title_from_md(final_md, "blog")

            md_filename = f"{safe_slug(blog_title)}.md"

            # Download strip
            dl_col1, dl_col2, spacer = st.columns([1.3, 1.8, 5])
            with dl_col1:
                st.download_button(
                    "⬇ Download .md",
                    data=final_md.encode("utf-8"),
                    file_name=md_filename,
                    mime="text/markdown",
                )
            with dl_col2:
                bundle = bundle_zip(final_md, md_filename, Path("images"))
                st.download_button(
                    "📦 Download Bundle",
                    data=bundle,
                    file_name=f"{safe_slug(blog_title)}_bundle.zip",
                    mime="application/zip",
                )

            st.markdown("<br>", unsafe_allow_html=True)

            # Markdown preview in a styled container
            st.markdown('<div class="markdown-preview">', unsafe_allow_html=True)
            render_markdown_with_local_images(final_md)
            st.markdown("</div>", unsafe_allow_html=True)

    # ── Images ────────────────────────────────────────────
    with tab_images:
        specs = out.get("image_specs") or []
        images_dir = Path("images")

        if not specs and not images_dir.exists():
            st.markdown(
                """
                <div class="empty-state">
                  <div class="es-icon">🖼️</div>
                  <div class="es-head">No images generated</div>
                  <div class="es-body">
                    This blog did not include an image generation step,
                    or the <code>images/</code> directory is empty.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            if specs:
                st.markdown(
                    '<div class="section-label">Image Specs</div>',
                    unsafe_allow_html=True,
                )
                with st.expander("View image plan"):
                    st.json(specs)

            if images_dir.exists():
                files = [p for p in images_dir.iterdir() if p.is_file()]
                if not files:
                    st.warning("`images/` directory exists but is empty.")
                else:
                    st.markdown(
                        '<div class="section-label">Generated Images</div>',
                        unsafe_allow_html=True,
                    )
                    # Two-column grid
                    cols = st.columns(2, gap="medium")
                    for idx, p in enumerate(sorted(files)):
                        with cols[idx % 2]:
                            st.image(str(p), caption=p.name, use_container_width=True)

                    st.markdown("<br>", unsafe_allow_html=True)
                    z = images_zip(images_dir)
                    if z:
                        st.download_button(
                            "⬇ Download Images (.zip)",
                            data=z,
                            file_name="images.zip",
                            mime="application/zip",
                        )

    # ── Logs ──────────────────────────────────────────────
    with tab_logs:
        if logs:
            st.session_state["logs"].extend(logs)

        st.markdown(
            '<div class="section-label">Event Stream</div>', unsafe_allow_html=True
        )

        log_count = len(st.session_state["logs"])
        st.markdown(
            f'<p style="font-size:.76rem;color:var(--muted);margin-bottom:.8rem;">'
            f'{log_count} event{"s" if log_count != 1 else ""} recorded this session</p>',
            unsafe_allow_html=True,
        )

        st.markdown('<div class="log-textarea">', unsafe_allow_html=True)
        st.text_area(
            "Log",
            value="\n\n".join(st.session_state["logs"][-80:]),
            height=520,
            label_visibility="collapsed",
        )
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("🗑 Clear Logs"):
            st.session_state["logs"] = []
            st.rerun()
