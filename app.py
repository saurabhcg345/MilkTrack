
import streamlit as st
import streamlit.components.v1 as components
import calendar
import os
from datetime import date

st.set_page_config(
    page_title="MilkTrack",
    page_icon="🥛",
    layout="wide"
)

# Connect our custom calendar
milk_calendar = components.declare_component(
    "milk_calendar",
    path=os.path.join(os.path.dirname(__file__), "calendar_component")
)

st.title("🥛 MilkTrack")
st.caption("Your daily milk collection and billing ledger")

# Default settings
if "price" not in st.session_state:
    st.session_state.price = 30.0

if "daily_quantity" not in st.session_state:
    st.session_state.daily_quantity = 500

if "records" not in st.session_state:
    st.session_state.records = {}

if "last_event" not in st.session_state:
    st.session_state.last_event = None

if "pending_date" not in st.session_state:
    st.session_state.pending_date = None


# Sidebar settings
with st.sidebar:
    st.header("⚙️ Settings")

    st.session_state.price = st.number_input(
        "Price per 500 ml (₹)",
        min_value=0.0,
        value=float(st.session_state.price),
        step=1.0,
        key="price_input"
    )

    st.session_state.daily_quantity = st.number_input(
        "Default daily quantity (ml)",
        min_value=1,
        value=int(st.session_state.daily_quantity),
        step=100,
        key="quantity_default_input"
    )


today = date.today()

# Month and year selection
year_options = list(range(today.year - 2, today.year + 3))

year = st.selectbox(
    "Year",
    year_options,
    index=2
)

month = st.selectbox(
    "Month",
    range(1, 13),
    index=today.month - 1,
    format_func=lambda m: calendar.month_name[m]
)

st.subheader(f"{calendar.month_name[month]} {year}")

st.markdown(
    "🟢 Normal &nbsp;&nbsp; 🔴 Skipped &nbsp;&nbsp; "
    "🔵 Custom quantity &nbsp;&nbsp; ⚪ Future date",
    unsafe_allow_html=True
)

st.caption(
    "Double-click to skip or restore a day. "
    "Triple-click to enter a custom quantity."
)


# Prepare records for the calendar
calendar_records = {}

for key, record in st.session_state.records.items():
    calendar_records[key] = record


# Show interactive calendar
event = milk_calendar(
    year=year,
    month=month,
    today=today.isoformat(),
    records=calendar_records,
    daily_quantity=st.session_state.daily_quantity,
    key="milk_calendar"
)


# Handle calendar interaction
if event and event.get("eventId") != st.session_state.last_event:

    st.session_state.last_event = event.get("eventId")

    selected_key = event.get("date")
    action = event.get("action")

    if selected_key and selected_key <= today.isoformat():

        if action == "skip":
            existing = st.session_state.records.get(
                selected_key,
                {
                    "quantity": st.session_state.daily_quantity,
                    "status": "normal"
                }
            )

            # Double-click toggles between skipped and normal
            if existing["status"] == "skipped":
                st.session_state.records[selected_key] = {
                    "quantity": st.session_state.daily_quantity,
                    "status": "normal"
                }
            else:
                st.session_state.records[selected_key] = {
                    "quantity": 0,
                    "status": "skipped"
                }

            st.rerun()

        elif action == "quantity":
            st.session_state.pending_date = selected_key
            st.rerun()


# Quantity popup
if st.session_state.pending_date:

    @st.dialog("🥛 Enter milk quantity")
    def quantity_popup():

        selected_key = st.session_state.pending_date

        existing = st.session_state.records.get(
            selected_key,
            {
                "quantity": st.session_state.daily_quantity,
                "status": "normal"
            }
        )

        st.write(f"Date: **{selected_key}**")

        with st.form("custom_quantity_form"):

            quantity = st.number_input(
                "Milk delivered (ml)",
                min_value=1,
               value=max(1, int(existing["quantity"] or st.session_state.daily_quantity)),
                step=100
            )

            save = st.form_submit_button("Save quantity")

            if save:
                st.session_state.records[selected_key] = {
                    "quantity": int(quantity),
                    "status": "extra"
                }

                st.session_state.pending_date = None
                st.rerun()

        if st.button("Cancel"):
            st.session_state.pending_date = None
            st.rerun()

    quantity_popup()


# Monthly bill
st.divider()
st.header("🧾 Monthly Bill")

days_in_month = calendar.monthrange(year, month)[1]

total_ml = 0

for day in range(1, days_in_month + 1):

    selected_date = date(year, month, day)

    # Do not count future dates
    if selected_date > today:
        continue

    key = selected_date.isoformat()

    record = st.session_state.records.get(
        key,
        {
            "quantity": st.session_state.daily_quantity,
            "status": "normal"
        }
    )

    total_ml += record["quantity"]


total_litres = total_ml / 1000
total_amount = (total_ml / 500) * st.session_state.price

col1, col2, col3 = st.columns(3)

col1.metric(
    "Milk collected",
    f"{total_litres:.2f} L"
)

col2.metric(
    "Price per 500 ml",
    f"₹{st.session_state.price:.2f}"
)

col3.metric(
    "Total bill",
    f"₹{total_amount:.2f}"
)

st.caption("MilkTrack — Your milk account, made simple.")
