"""Shared visual system for AURA's authenticated product surfaces."""

from __future__ import annotations

import html

import streamlit as st


def render_product_design() -> None:
    """Apply one calm, accessible visual language across every AURA page."""
    st.markdown(
        """
<style>
:root {
    --aura-bg: #090b10;
    --aura-panel: #11141b;
    --aura-panel-strong: #171b24;
    --aura-line: rgba(255, 255, 255, .085);
    --aura-line-strong: rgba(255, 255, 255, .15);
    --aura-text: #f4f6fb;
    --aura-muted: #969dab;
    --aura-faint: #666e7d;
    --aura-accent: #ff6268;
    --aura-accent-soft: rgba(255, 98, 104, .12);
    --aura-blue: #82aaff;
    --aura-green: #63d7a8;
    --aura-amber: #f4bd62;
    --aura-radius: 16px;
}

html { scroll-behavior: smooth; }
body, .stApp {
    color: var(--aura-text);
    background: var(--aura-bg);
    font-family: Inter, ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 72% -5%, rgba(93, 118, 188, .12), transparent 29rem),
        radial-gradient(circle at 36% 18%, rgba(255, 98, 104, .035), transparent 23rem),
        var(--aura-bg);
}
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; }
.block-container {
    width: min(100%, 1280px);
    max-width: 1280px;
    padding: 2.65rem 2.25rem 5rem;
}
h1, h2, h3, h4 {
    color: var(--aura-text);
    letter-spacing: -.035em;
}
h1 { font-size: clamp(2.15rem, 4.3vw, 3.65rem); font-weight: 610; line-height: 1.03; }
h2 { font-weight: 600; }
h3, h4 { font-weight: 590; }
p, li { line-height: 1.62; }
a { color: #bdcdf7; }
:focus-visible { outline: 2px solid var(--aura-blue) !important; outline-offset: 2px; }

/* Inputs and buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
    min-height: 2.75rem;
    border: 1px solid var(--aura-line-strong);
    border-radius: 12px;
    color: #e8ebf2;
    background: rgba(255, 255, 255, .035);
    box-shadow: none;
    font-weight: 590;
    transition: border-color .18s ease, background .18s ease, transform .18s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
    border-color: rgba(255, 255, 255, .24);
    color: white;
    background: rgba(255, 255, 255, .075);
    transform: translateY(-1px);
}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
    border-color: #f46a6f;
    color: #12090a;
    background: linear-gradient(135deg, #ff8589, #ff5c62);
    box-shadow: 0 10px 28px rgba(255, 76, 83, .16);
}
.stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
    border-color: #ff9ca0;
    color: #100708;
    background: linear-gradient(135deg, #ff979a, #ff666c);
}
.stTextInput input, .stTextArea textarea, .stNumberInput input,
[data-baseweb="select"] > div, [data-testid="stDateInput"] input {
    border-color: var(--aura-line) !important;
    border-radius: 11px !important;
    color: var(--aura-text) !important;
    background: rgba(255, 255, 255, .035) !important;
}
.stTextInput input:focus, .stTextArea textarea:focus, .stNumberInput input:focus {
    border-color: rgba(130, 170, 255, .75) !important;
    box-shadow: 0 0 0 3px rgba(130, 170, 255, .10) !important;
}

/* Product surfaces */
[data-testid="stForm"], [data-testid="stExpander"], [data-testid="stMetric"],
[data-testid="stAlertContainer"], [data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--aura-line) !important;
    border-radius: var(--aura-radius) !important;
}
[data-testid="stForm"] {
    padding: 1.25rem 1.25rem .85rem;
    background: rgba(255, 255, 255, .022);
}
[data-testid="stMetric"] {
    min-height: 116px;
    padding: 1.05rem 1.15rem;
    background: linear-gradient(145deg, rgba(255,255,255,.045), rgba(255,255,255,.018));
    box-shadow: inset 0 1px 0 rgba(255,255,255,.03);
}
[data-testid="stMetricLabel"] { color: var(--aura-muted); }
[data-testid="stMetricValue"] { letter-spacing: -.045em; font-weight: 650; }
[data-testid="stAlertContainer"] { background: rgba(255,255,255,.025); }
[data-testid="stExpander"] { background: rgba(255,255,255,.018); }
.stTabs [data-baseweb="tab-list"] {
    gap: .35rem;
    border-bottom: 1px solid var(--aura-line);
}
.stTabs [data-baseweb="tab"] {
    height: 3rem;
    padding: 0 1rem;
    border-radius: 10px 10px 0 0;
    color: var(--aura-muted);
}
.stTabs [aria-selected="true"] { color: white; background: rgba(255,255,255,.045); }
.stProgress > div > div { background: rgba(255,255,255,.08); }
.stProgress > div > div > div { background: linear-gradient(90deg, var(--aura-accent), #ff9a7c); }
hr { border-color: var(--aura-line) !important; }

/* Chat */
[data-testid="stChatMessage"] {
    padding: 1rem 1.1rem;
    border: 1px solid transparent;
    border-radius: 16px;
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    border-color: var(--aura-line);
    background: rgba(255,255,255,.025);
}
[data-testid="stChatInput"] {
    max-width: 900px;
    margin-inline: auto;
}
[data-testid="stChatInput"] > div {
    border: 1px solid var(--aura-line-strong) !important;
    border-radius: 22px !important;
    background: rgba(22, 25, 34, .96) !important;
    box-shadow: 0 18px 50px rgba(0,0,0,.28) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    width: 292px !important;
    border-right: 1px solid var(--aura-line);
    background: linear-gradient(180deg, #11141b, #0d1016);
}
[data-testid="stSidebar"] > div:first-child { padding: 1.15rem .9rem 1rem; }
[data-testid="stSidebar"] div[role="radiogroup"] { gap: .2rem; }
[data-testid="stSidebar"] div[role="radiogroup"] label {
    min-height: 2.55rem;
    padding: .55rem .68rem;
    border: 0 !important;
    border-radius: 10px;
    color: #afb5c0;
    background: transparent;
}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover { color: white; background: rgba(255,255,255,.055); }
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    color: white;
    background: rgba(255,255,255,.08);
    box-shadow: inset 2px 0 0 var(--aura-accent);
}
[data-testid="stSidebar"] div[role="radiogroup"] [data-testid="stMarkdownContainer"] p { font-size: .91rem; }

/* AURA-specific components */
.aura-brand-lockup { display: flex; align-items: center; gap: .72rem; margin: .15rem .35rem 1rem; }
.aura-brand-mark {
    width: 2.25rem; height: 2.25rem; display: grid; place-items: center;
    border: 1px solid rgba(255,98,104,.22); border-radius: 11px;
    color: #ff8589; background: rgba(255,98,104,.08); font-size: 1.02rem;
    box-shadow: 0 0 24px rgba(255,98,104,.08);
}
.aura-brand-name { color: white; font-size: 1rem; font-weight: 720; letter-spacing: .12em; }
.aura-brand-subtitle { margin-top: .12rem; color: var(--aura-faint); font-size: .67rem; letter-spacing: .08em; text-transform: uppercase; }
.aura-nav-label { margin: 1.25rem .45rem .4rem; color: #5f6775; font-size: .64rem; font-weight: 720; letter-spacing: .13em; text-transform: uppercase; }
.aura-system-pill {
    display: flex; align-items: center; gap: .55rem; margin: .35rem .3rem .8rem;
    padding: .62rem .7rem; border: 1px solid var(--aura-line); border-radius: 10px;
    color: #8e96a4; background: rgba(255,255,255,.02); font-size: .7rem;
}
.aura-system-pill i { width: .42rem; height: .42rem; border-radius: 50%; background: var(--aura-green); box-shadow: 0 0 0 4px rgba(99,215,168,.08); }
.aura-page-kicker { margin-bottom: .65rem; color: var(--aura-accent); font-size: .68rem; font-weight: 720; letter-spacing: .14em; text-transform: uppercase; }
.aura-page-caption { max-width: 760px; margin: -.55rem 0 1.7rem; color: var(--aura-muted); font-size: 1rem; line-height: 1.6; }
.aura-card {
    height: 100%; padding: 1.15rem 1.2rem; border: 1px solid var(--aura-line);
    border-radius: var(--aura-radius); background: rgba(255,255,255,.023);
}
.aura-card-label { color: var(--aura-faint); font-size: .65rem; font-weight: 720; letter-spacing: .11em; text-transform: uppercase; }
.aura-card-title { margin: .52rem 0 .35rem; color: white; font-size: 1.05rem; font-weight: 620; }
.aura-card-copy { color: var(--aura-muted); font-size: .86rem; line-height: 1.55; }
.aura-empty {
    padding: 1.6rem; border: 1px dashed rgba(255,255,255,.14); border-radius: var(--aura-radius);
    color: var(--aura-muted); text-align: center; background: rgba(255,255,255,.012);
}
.aura-chip-row { display: flex; flex-wrap: wrap; gap: .45rem; margin: .65rem 0 1.15rem; }
.aura-chip { padding: .34rem .62rem; border: 1px solid var(--aura-line); border-radius: 999px; color: #aab0bc; background: rgba(255,255,255,.025); font-size: .7rem; }
.aura-home-context { max-width: 900px; margin: .65rem auto 1.1rem; text-align: center; color: #747c89; font-size: .78rem; }
.aura-auth-brand { margin: 8vh auto 1.8rem; text-align: center; }
.aura-auth-mark {
    width: 3.4rem; height: 3.4rem; margin: 0 auto 1rem; display: grid; place-items: center;
    border: 1px solid rgba(255,98,104,.22); border-radius: 18px; color: #ff7e83;
    background: rgba(255,98,104,.08); box-shadow: 0 0 60px rgba(255,98,104,.1); font-size: 1.45rem;
}
.aura-auth-brand strong { display: block; color: white; font-size: 1rem; letter-spacing: .17em; }
.aura-auth-brand span { display: block; margin-top: .35rem; color: var(--aura-faint); font-size: .72rem; }

@media (max-width: 760px) {
    .block-container { padding: 1.65rem 1rem 4.5rem; }
    h1 { font-size: 2.25rem; }
    [data-testid="stMetric"] { min-height: 98px; padding: .8rem; }
    .aura-auth-brand { margin-top: 4vh; }
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; animation-duration: .01ms !important; animation-iteration-count: 1 !important; }
}
</style>
""",
        unsafe_allow_html=True,
    )


def render_page_intro(kicker: str, title: str, caption: str) -> None:
    st.markdown(
        f'<div class="aura-page-kicker">{html.escape(kicker)}</div>',
        unsafe_allow_html=True,
    )
    st.title(title)
    st.markdown(
        f'<div class="aura-page-caption">{html.escape(caption)}</div>',
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, detail: str) -> None:
    st.markdown(
        (
            '<div class="aura-empty">'
            f'<strong>{html.escape(title)}</strong><br>'
            f'<span>{html.escape(detail)}</span>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )

