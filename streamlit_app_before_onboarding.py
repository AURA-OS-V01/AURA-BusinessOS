
import streamlit as st

from dotenv import load_dotenv

from core.ai.chat.aura_chat_agent import AURAChatAgent

from core.business.business_entity import BusinessEntity

load_dotenv(dotenv_path=".env")

st.set_page_config(

    page_title="AURA BusinessOS",

    page_icon="🧠",

)

st.title("AURA BusinessOS")

st.caption("Owner Agent — Memory Test")

business = BusinessEntity(

    id="b_carwash_01",

    name="Harare Mobile Car Wash",

    industry="Automotive Services",

    location="Harare",

    stage="startup",

    memory_id="mem_carwash_01",

)

if "agent" not in st.session_state:

    st.session_state.agent = AURAChatAgent(business)

if "messages" not in st.session_state:

    st.session_state.messages = []

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.write(message["content"])

prompt = st.chat_input("Talk to AURA...")

if prompt:

    st.session_state.messages.append(

        {

            "role": "user",

            "content": prompt,

        }

    )

    with st.chat_message("assistant"):

        with st.spinner("AURA is thinking..."):

            try:

                response = st.session_state.agent.ask(prompt)

            except Exception as exc:

                response = f"AURA error: {exc}"

        st.write(response)

    st.session_state.messages.append(

        {

            "role": "assistant",

            "content": response,

        }

    )

