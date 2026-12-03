# Author: Minh Nguyen
"""Campus Print Desk chat and staff review."""

import streamlit as st

from agent import SupportChatbot
from database import (
    all_orders,
    all_services,
    approve_request,
    create_tables,
    find_service,
    reject_request,
    service_names,
    set_service_price,
    status_report,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from settings import DB_FILE, INSTRUCTIONS
from tools import PrintDeskTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Use keyword rules alone, or fall back to them if Ollama is unavailable."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    from ollama_model import OllamaModel
    from settings import MODEL_NAME

    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Escape dollar signs so prices display as text instead of math."""
    st.markdown(text.replace("$", "\\$"))


st.set_page_config(page_title="Campus Print Desk")
create_tables(DB_FILE)
st.title("Campus Print Desk")
choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is unavailable, keyword rules answer order and service lookups. "
    "Keyword rules cannot file pickup changes or check request decisions."
)

if "bot" not in st.session_state:
    st.session_state.bot = SupportChatbot(
        "Piper", INSTRUCTIONS, PrintDeskTools(DB_FILE), KeywordModel()
    )
bot = st.session_state.bot
bot.model = make_model(choice)

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])
with chat_tab:
    st.caption("Ask Piper about print orders, service prices, or pickup-date changes.")
    st.caption(
        "Do not enter payment card details. Contact print-desk staff for payment help."
    )
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])
    user_message = st.chat_input(
        "Ask Piper about an order, a service, or a pickup change"
    )
    if user_message:
        with st.spinner("Piper is thinking..."):
            bot.respond(user_message)
        st.rerun()

with staff_tab:
    st.caption("For print-desk staff. This course demo has no staff sign-in.")
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice
    st.subheader("Waiting for approval")
    waiting = waiting_requests(DB_FILE)
    if waiting == []:
        st.write("Nothing is waiting.")
    for request in waiting:
        number = request["number"]
        text_col, approve_col, reject_col = st.columns([4, 1, 1])
        # Show customer-supplied values as plain text.
        text_col.text(
            f"Request {number}: {request['order_id']} to {request['new_value']}"
        )
        if approve_col.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()
        if reject_col.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    st.subheader("Print orders")
    st.dataframe(all_orders(DB_FILE), hide_index=True)
    st.subheader("Orders by status")
    st.dataframe(status_report(DB_FILE), hide_index=True)
    st.subheader("Service prices")
    st.dataframe(all_services(DB_FILE), hide_index=True)

    st.subheader("Edit a service price")
    # Keep selection outside the form so changing it loads that service's price.
    selected = st.selectbox("Service", service_names(DB_FILE))
    service = find_service(DB_FILE, selected)
    with st.form("service_price"):
        price = st.number_input(
            f"New price ({service['price_unit']})",
            min_value=0.0,
            value=float(service["price"]),
            step=0.01,
            format="%.2f",
            key=f"price_{selected}",
        )
        if st.form_submit_button("Save"):
            set_service_price(DB_FILE, selected, price)
            st.session_state.notice = (
                f"The price of {selected} is now ${price:.2f} {service['price_unit']}."
            )
            st.rerun()
