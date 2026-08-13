import os
import sqlite3
import hashlib
import base64
import json
import numpy as np
import pandas as pd
import streamlit as st
from openai import OpenAI
from duckduckgo_search import DDGS

DB_FILE = "aura_startup.db"

TEMPLATES_INFO = {
    "business_canvas": {
        "icon": "📋",
        "title": "Lean Business Canvas & Plan",
        "category": "🚀 Launch & Ideation",
        "short": "Generate a 1-page business model canvas and loan-ready business plan draft.",
    },
    "startup_calculator": {
        "icon": "💰",
        "title": "Startup Cost & Breakeven Calculator",
        "category": "🚀 Launch & Ideation",
        "short": "Estimate upfront equipment, license, and operating costs to find your breakeven point.",
    },
    "brand_builder": {
        "icon": "💡",
        "title": "Brand Story & Name Studio",
        "category": "🚀 Launch & Ideation",
        "short": "Generate business names, taglines, brand voice guidelines, and elevator pitches.",
    },
    "invoice_generator": {
        "icon": "🧾",
        "title": "Invoicing & Client Quote Hub",
        "category": "⚙️ Day-to-Day Operations",
        "short": "Create professional quotes, estimate invoices, and track pending payments.",
    },
    "inventory_tracker": {
        "icon": "📦",
        "title": "Inventory & Stock Manager",
        "category": "⚙️ Day-to-Day Operations",
        "short": "Track product stock levels, cost per unit, profit margins, and reorder alerts.",
    },
    "social_planner": {
        "icon": "📱",
        "title": "Social Media & Content Calendar",
        "category": "📣 Marketing & Sales",
        "short": "Generate monthly promotional posts for Instagram, Facebook, TikTok, and LinkedIn.",
    },
    "local_seo": {
        "icon": "⭐",
        "title": "Local SEO & Customer Reviews",
        "category": "📣 Marketing & Sales",
        "short": "Optimize Google Business profile, generate review requests, and respond to clients.",
    },
    "contract_builder": {
        "icon": "📄",
        "title": "Service Agreements & Legal Contracts",
        "category": "⚖️ Legal & Compliance",
        "short": "Generate standard client agreements, contractor terms, and client NDAs.",
    }
}

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE, password_hash TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS businesses (id TEXT PRIMARY KEY, user_id TEXT, name TEXT, industry TEXT, revenue REAL, expenses REAL, runway REAL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS chats (id TEXT PRIMARY KEY, user_id TEXT, role TEXT, content TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS installed_templates (user_id TEXT, template_id TEXT, PRIMARY KEY (user_id, template_id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS leads (id TEXT PRIMARY KEY, user_id TEXT, client_name TEXT, value REAL, stage TEXT, contact TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS expenses (id TEXT PRIMARY KEY, user_id TEXT, vendor TEXT, amount REAL, category TEXT, date TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS employees (id TEXT PRIMARY KEY, user_id TEXT, name TEXT, role TEXT, status TEXT, nda_signed INTEGER)''')
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS branding (user_id TEXT PRIMARY KEY, company_name TEXT, logo_url TEXT, accent_color TEXT, address TEXT, openai_api_key TEXT)''')
    try:
        cursor.execute("ALTER TABLE branding ADD COLUMN openai_api_key TEXT")
    except sqlite3.OperationalError:
        pass
        
    conn.commit()
    conn.close()

init_db()

def hash_pass(password):
    return hashlib.sha256(password.encode()).hexdigest()

st.set_page_config(page_title="AURA OS", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "current_view" not in st.session_state:
    st.session_state.current_view = "💬 Copilot"

def render_auth():
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #00FFCC; font-weight: 900; letter-spacing: -1px;'>⚡ AURA OS</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #94A3B8; font-size: 1.1rem;'>Autonomous AI Business Operating System</p><br>", unsafe_allow_html=True)
    
    _, col2, _ = st.columns([1, 1.2, 1])
    with col2:
        tab_login, tab_signup = st.tabs(["🔑 Sign In", "🚀 Launch Workspace"])
        with tab_login:
            email = st.text_input("Email", key="l_email")
            password = st.text_input("Password", type="password", key="l_pass")
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Enter OS", use_container_width=True):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("SELECT id, email FROM users WHERE email = ? AND password_hash = ?", (email, hash_pass(password)))
                user = cursor.fetchone()
                conn.close()
                if user:
                    st.session_state.user_id = user[0]
                    st.session_state.user_email = user[1]
                    st.rerun()
                else:
                    st.error("Invalid credentials.")
        with tab_signup:
            s_email = st.text_input("Email", key="s_email")
            s_pass = st.text_input("Password", type="password", key="s_pass")
            b_name = st.text_input("Business Name", value="Apex Services")
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Create Business OS", use_container_width=True):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                try:
                    uid = f"u_{np.random.randint(1e5, 9e5)}"
                    bid = f"b_{np.random.randint(1e5, 9e5)}"
                    cursor.execute("INSERT INTO users VALUES (?, ?, ?)", (uid, s_email, hash_pass(s_pass)))
                    cursor.execute("INSERT INTO businesses VALUES (?, ?, ?, ?, ?, ?, ?)", (bid, uid, b_name, "Services & Retail", 12500.0, 4200.0, 10.0))
                    cursor.execute("INSERT INTO branding (user_id, company_name, accent_color, address, openai_api_key) VALUES (?, ?, ?, ?, ?)", (uid, b_name, "#00FFCC", "123 Business St, Tech City", ""))
                    conn.commit()
                    st.success("Workspace created! Please sign in.")
                except Exception as e:
                    st.error(f"Error: {e}")
                finally:
                    conn.close()

if not st.session_state.user_id:
    render_auth()
    st.stop()

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("SELECT id, name, industry, revenue, expenses, runway FROM businesses WHERE user_id = ?", (st.session_state.user_id,))
biz = cursor.fetchone()
cursor.execute("SELECT company_name, logo_url, accent_color, address, openai_api_key FROM branding WHERE user_id = ?", (st.session_state.user_id,))
brand = cursor.fetchone()
if not brand:
    brand = (biz[1], "", "#00FFCC", "Main St", "")
cursor.execute("SELECT template_id FROM installed_templates WHERE user_id = ?", (st.session_state.user_id,))
installed = [row[0] for row in cursor.fetchall()]
conn.close()

biz_id, biz_name, biz_industry, biz_rev, biz_exp, biz_runway = biz
brand_name, brand_logo, brand_accent, brand_addr, saved_openai_key = brand
active_openai_key = saved_openai_key if saved_openai_key else os.getenv("OPENAI_API_KEY", "")

user_display_name = st.session_state.user_email.split("@")[0].capitalize() if st.session_state.user_email else "there"

# --- GEMINI ULTRA-CLEAN DARK STYLING ---
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
    
    * {{ font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif; }}
    
    /* Background with dark radial gradient like Gemini */
    .stApp {{
        background: radial-gradient(circle at 50% 55%, #151928 0%, #0A0C12 80%) !important;
        color: #E2E8F0 !important;
    }}
    
    header[data-testid="stHeader"] {{
        background: transparent !important;
    }}
    
    footer {{ display: none !important; }}

    /* Sidebar minimal styling */
    section[data-testid="stSidebar"] {{
        background-color: #0B0E14 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05) !important;
        padding-top: 0.5rem;
    }}
    .sidebar-title {{
        font-size: 1.1rem; font-weight: 700; color: #F1F5F9;
        letter-spacing: -0.3px; padding: 4px 8px 12px 8px;
    }}
    .nav-header {{
        font-size: 0.70rem; font-weight: 700; text-transform: uppercase;
        color: #475569; letter-spacing: 0.8px; margin: 16px 8px 6px 8px;
    }}

    /* Gemini Hero Banner */
    .gemini-hero {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        margin-top: 10vh;
        margin-bottom: 4vh;
        text-align: center;
    }}
    .gemini-title {{
        font-size: 2.8rem;
        font-weight: 500;
        color: #E2E8F0;
        letter-spacing: -0.5px;
        margin-bottom: 8px;
    }}
    .gemini-subtitle {{
        color: #64748B;
        font-size: 0.95rem;
    }}

    /* Floating Capsule Chat Input */
    div[data-testid="stChatInput"] {{
        max-width: 760px !important;
        margin: 0 auto !important;
        border-radius: 30px !important;
        background: #1C202C !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35) !important;
    }}
    div[data-testid="stChatInput"] textarea {{
        color: #F1F5F9 !important;
        font-size: 0.95rem !important;
    }}

    /* Sleek Cards */
    .aura-card {{
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px; padding: 20px; margin-bottom: 16px;
    }}
    .aura-card-interactive {{
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px; padding: 16px; transition: all 0.2s ease;
    }}
    .aura-card-interactive:hover {{
        border-color: {brand_accent}; background: rgba(255, 255, 255, 0.04);
    }}
    .stButton > button {{
        background: rgba(255, 255, 255, 0.03); color: #94A3B8;
        border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 10px;
        font-weight: 500; font-size: 0.85rem; transition: all 0.2s ease; text-align: left;
    }}
    .stButton > button:hover {{
        background: rgba(255, 255, 255, 0.08); color: #F8FAFC; border-color: rgba(255, 255, 255, 0.15);
    }}
    div[data-testid="stMetric"] {{
        background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.05);
        padding: 18px 22px; border-radius: 16px;
    }}
    div[data-testid="stMetricValue"] {{ color: {brand_accent} !important; font-size: 2rem !important; font-weight: 700; }}
</style>
""", unsafe_allow_html=True)

# Sidebar Navigation
with st.sidebar:
    st.markdown(f'<div class="sidebar-title">⚡ {brand_name}</div>', unsafe_allow_html=True)
    
    status_color = "#00FFCC" if active_openai_key else "#EF4444"
    status_text = "Connected" if active_openai_key else "Disconnected"
    st.markdown(f'<div style="padding: 0 8px 12px 8px; font-size:0.75rem; color:#64748B;">OpenAI: <span style="color:{status_color}; font-weight:600;">{status_text}</span></div>', unsafe_allow_html=True)
    
    st.markdown('<div class="nav-header">Core Modules</div>', unsafe_allow_html=True)
    core_items = [
        ("💬 Copilot", "Copilot"),
        ("📊 Financials", "Financials"),
        ("📋 Sales CRM", "Sales CRM"),
        ("👥 Team & HR", "Team & HR"),
        ("🌐 Website Builder", "Website"),
        ("⚙️ Settings Panel", "Settings"),
        ("🛍️ Template Store", "Template Store")
    ]
    for label, key in core_items:
        if st.button(label, key=f"nav_{key}", use_container_width=True):
            st.session_state.current_view = label
            st.rerun()

    if installed:
        st.markdown('<div class="nav-header">Installed Tools</div>', unsafe_allow_html=True)
        for t_id in installed:
            if t_id in TEMPLATES_INFO:
                info = TEMPLATES_INFO[t_id]
                lbl = f"{info['icon']} {info['title']}"
                if st.button(lbl, key=f"nav_inst_{t_id}", use_container_width=True):
                    st.session_state.current_view = lbl
                    st.rerun()

    st.markdown("---")
    if st.button("🚪 Sign Out", key="btn_logout", use_container_width=True):
        st.session_state.user_id = None
        st.rerun()

view = st.session_state.current_view

# Agent tools definition
def search_web(query: str) -> str:
    try:
        results = DDGS().text(query, max_results=3)
        return json.dumps(results)
    except Exception as e:
        return f"Search error: {e}"

def get_financials() -> str:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name, industry, revenue, expenses, runway FROM businesses WHERE user_id = ?", (st.session_state.user_id,))
    row = cursor.fetchone()
    conn.close()
    return json.dumps({"business": row[0], "industry": row[1], "revenue": row[2], "expenses": row[3], "runway": row[4]})

def add_crm_lead(client_name: str, value: float, stage: str, contact: str) -> str:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    lid = f"l_{np.random.randint(1e5, 9e5)}"
    cursor.execute("INSERT INTO leads VALUES (?, ?, ?, ?, ?, ?)", (lid, st.session_state.user_id, client_name, value, stage, contact))
    conn.commit()
    conn.close()
    return f"Success: Added lead '{client_name}' worth ${value} under stage '{stage}'."

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the live web for industry stats, competitors, and trends.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Search query keywords"}},
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_financials",
            "description": "Fetch current revenue, expenses, and runway for the business.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_crm_lead",
            "description": "Add a prospective client lead to the CRM pipeline.",
            "parameters": {
                "type": "object",
                "properties": {
                    "client_name": {"type": "string"},
                    "value": {"type": "number"},
                    "stage": {"type": "string", "enum": ["New Lead", "Contacted", "Proposal Sent", "Closed Won"]},
                    "contact": {"type": "string"}
                },
                "required": ["client_name", "value", "stage", "contact"]
            }
        }
    }
]

if "Copilot" in view:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT role, content FROM chats WHERE user_id = ? ORDER BY timestamp", (st.session_state.user_id,))
    messages = cursor.fetchall()
    conn.close()

    if not messages:
        st.markdown(f"""
        <div class="gemini-hero">
            <div class="gemini-title">Ask away, {user_display_name}!</div>
            <div class="gemini-subtitle">AURA AI • {biz_name} Autonomous Operating System</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"<h3 style='text-align:center; color:#94A3B8; font-weight:400; margin-bottom: 24px;'>AURA Copilot • {biz_name}</h3>", unsafe_allow_html=True)

    chat_container = st.container()
    with chat_container:
        for role, content in messages:
            with st.chat_message(role):
                st.markdown(content)

    if prompt := st.chat_input("Ask AURA or command actions..."):
        if not active_openai_key:
            st.error("⚠️ OpenAI API key is missing. Please enter it in the 'Settings Panel' menu.")
        else:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO chats (id, user_id, role, content) VALUES (?, ?, ?, ?)", (str(np.random.randint(1e9, 2e9)), st.session_state.user_id, "user", prompt))
            conn.commit()
            conn.close()
            
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(prompt)

                try:
                    client = OpenAI(api_key=active_openai_key)
                    history_messages = [
                        {"role": "system", "content": f"You are AURA, an intelligent AI co-founder for {biz_name}. You have access to tools to search the web, query financial metrics, and add CRM leads autonomously."},
                        {"role": "user", "content": prompt}
                    ]
                    
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=history_messages,
                        tools=tools_schema,
                        tool_choice="auto"
                    )
                    
                    response_message = response.choices[0].message
                    tool_calls = response_message.tool_calls

                    if tool_calls:
                        history_messages.append(response_message)
                        for tool_call in tool_calls:
                            fn_name = tool_call.function.name
                            fn_args = json.loads(tool_call.function.arguments)
                            
                            if fn_name == "search_web":
                                fn_result = search_web(**fn_args)
                            elif fn_name == "get_financials":
                                fn_result = get_financials()
                            elif fn_name == "add_crm_lead":
                                fn_result = add_crm_lead(**fn_args)
                            else:
                                fn_result = "Tool not found."
                                
                            history_messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": fn_result
                            })
                        
                        second_response = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=history_messages
                        )
                        reply = second_response.choices[0].message.content
                    else:
                        reply = response_message.content

                except Exception as e:
                    reply = f"⚠️ OpenAI Connection Error: {e}"

                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO chats (id, user_id, role, content) VALUES (?, ?, ?, ?)", (str(np.random.randint(1e9, 2e9)), st.session_state.user_id, "assistant", reply))
                conn.commit()
                conn.close()

                with st.chat_message("assistant"):
                    st.markdown(reply)

elif "Financials" in view:
    st.markdown(f"<h2>{view}</h2><br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Monthly Revenue", f"${biz_rev:,.2f}")
    c2.metric("Monthly Expenses", f"${biz_exp:,.2f}")
    c3.metric("Estimated Runway", f"{biz_runway} Months")

elif "Sales CRM" in view:
    st.markdown(f"<h2>{view}</h2><br>", unsafe_allow_html=True)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, client_name, value, stage, contact FROM leads WHERE user_id = ?", (st.session_state.user_id,))
    leads = cursor.fetchall()
    conn.close()

    cols = st.columns(4)
    stages = ["New Lead", "Contacted", "Proposal Sent", "Closed Won"]
    for i, stage in enumerate(stages):
        with cols[i]:
            st.markdown(f"#### {stage}")
            for lead in leads:
                lid, name, val, lstage, contact = lead
                if lstage == stage:
                    st.markdown(f"""
                    <div class="aura-card-interactive">
                        <strong>{name}</strong><br>
                        <span style="color:{brand_accent}; font-weight:700;">${val:,.0f}</span><br>
                        <small style="color:#64748B;">{contact}</small>
                    </div>
                    """, unsafe_allow_html=True)

elif "Settings Panel" in view:
    st.markdown(f"<h2>{view}</h2><br>", unsafe_allow_html=True)
    st.markdown('<div class="aura-card">', unsafe_allow_html=True)
    
    st_tab_brand, st_tab_ai, st_tab_security, st_tab_system = st.tabs(["🏢 Company Profile", "🤖 AI Integration", "🔒 Account Security", "⚙️ System Diagnostics"])
    
    with st_tab_brand:
        with st.form("settings_brand_form"):
            st.markdown("### Company & Branding Configuration")
            cname = st.text_input("Company Name", value=brand_name)
            caccent = st.color_picker("Brand Accent Color", value=brand_accent)
            caddr = st.text_area("Official Business Address", value=brand_addr)
            
            if st.form_submit_button("Save Profile Settings"):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO branding (user_id, company_name, logo_url, accent_color, address, openai_api_key) VALUES (?, ?, ?, ?, ?, ?)", 
                               (st.session_state.user_id, cname, brand_logo, caccent, caddr, saved_openai_key))
                cursor.execute("UPDATE businesses SET name = ? WHERE user_id = ?", (cname, st.session_state.user_id))
                conn.commit()
                conn.close()
                st.success("Company profile settings updated successfully!")
                st.rerun()

    with st_tab_ai:
        with st.form("settings_ai_form"):
            st.markdown("### OpenAI API Key Configuration")
            st.markdown("Enter your OpenAI API key to power AURA Copilot with autonomous tool calling and web intelligence.")
            api_input = st.text_input("OpenAI API Key", value=saved_openai_key, type="password", help="Format: sk-...")
            
            if st.form_submit_button("Save AI Credentials"):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO branding (user_id, company_name, logo_url, accent_color, address, openai_api_key) VALUES (?, ?, ?, ?, ?, ?)", 
                               (st.session_state.user_id, brand_name, brand_logo, brand_accent, brand_addr, api_input))
                conn.commit()
                conn.close()
                st.success("OpenAI credentials saved successfully!")
                st.rerun()

    with st_tab_security:
        with st.form("settings_security_form"):
            st.markdown("### Password & Access Security")
            old_pass = st.text_input("Current Password", type="password")
            new_pass = st.text_input("New Password", type="password")
            confirm_pass = st.text_input("Confirm New Password", type="password")
            
            if st.form_submit_button("Update Password"):
                if new_pass != confirm_pass:
                    st.error("New passwords do not match.")
                elif not new_pass:
                    st.error("Password cannot be empty.")
                else:
                    conn = sqlite3.connect(DB_FILE)
                    cursor = conn.cursor()
                    cursor.execute("SELECT password_hash FROM users WHERE id = ?", (st.session_state.user_id,))
                    current_hash = cursor.fetchone()[0]
                    if hash_pass(old_pass) != current_hash:
                        st.error("Incorrect current password.")
                    else:
                        cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_pass(new_pass), st.session_state.user_id))
                        conn.commit()
                        st.success("Password updated securely!")
                    conn.close()

    with st_tab_system:
        st.markdown("### System Health & Environment")
        st.markdown(f"**Database:** `{DB_FILE}` (SQLite)")
        st.markdown(f"**Active User ID:** `{st.session_state.user_id}`")
        st.markdown(f"**Installed Modules:** {len(installed)} extra tools")
        
        if st.button("🧹 Clear Chat History Cache"):
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM chats WHERE user_id = ?", (st.session_state.user_id,))
            conn.commit()
            conn.close()
            st.success("Chat history cleared successfully!")
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

elif "Template Store" in view:
    st.markdown(f"<h2>{view}</h2><br>", unsafe_allow_html=True)
    for t_id, meta in TEMPLATES_INFO.items():
        st.markdown(f"""
        <div class="aura-card-interactive" style="margin-bottom:12px;">
            <h4 style="margin:0;">{meta['icon']} {meta['title']}</h4>
            <p style="color:#94A3B8; margin:4px 0 12px 0; font-size:0.9rem;">{meta['short']}</p>
        </div>
        """, unsafe_allow_html=True)
        if t_id in installed:
            st.caption("✅ Installed")
        elif st.button("Install Tool", key=f"inst_{t_id}"):
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("INSERT OR IGNORE INTO installed_templates VALUES (?, ?)", (st.session_state.user_id, t_id))
            conn.commit()
            conn.close()
            st.rerun()

else:
    st.markdown(f'<div class="aura-card"><h3>{view}</h3><p style="color:#94A3B8;">Tool module active.</p></div>', unsafe_allow_html=True)
    
# --- OpenAI Integration ---
import os
from openai import OpenAI

def ask_aura_ai(prompt, system_instruction="You are Aura, an intelligent assistant for business startups."):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "Error: OpenAI API key not found in environment variables."
    
    client = OpenAI(api_key=api_key)
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"OpenAI API Error: {str(e)}"

# --- Gemini API Integration ---
import os
from google import genai
from google.genai import types

def ask_aura_ai(prompt, system_instruction="You are Aura, an intelligent assistant for business startups."):
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return "Error: GEMINI_API_KEY environment variable not set."
    
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            )
        )
        return response.text
    except Exception as e:
        return f"Gemini API Error: {str(e)}"
