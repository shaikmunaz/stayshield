import calendar
import datetime
import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="StayShield", page_icon="🛡️", layout="wide")


@st.cache_resource
def load_model():
    return joblib.load("hotel_model.pkl")


model = load_model() 
CANCEL = list(model.classes_).index(1)  # class 1 = cancelled
MONTHS = list(calendar.month_name)[1:]

st.markdown("""
<style>
#MainMenu, footer, header {visibility: hidden;}
.stApp {background: radial-gradient(circle at 15% 10%, #1e1b4b 0%, #0b1020 45%, #020617 100%);}
.hero {text-align: center; padding: 30px 10px 10px;}
.hero h1 {font-size: 3rem; margin: 0; background: linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6);
          -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.hero p {color: #94a3b8; letter-spacing: 3px; font-size: .85rem; text-transform: uppercase;}
.ticket {display: flex; border-radius: 22px; overflow: hidden; margin: 18px 0;
         background: linear-gradient(135deg,#111936,#1e293b); border: 1px solid #334155;
         box-shadow: 0 0 40px rgba(34,211,238,.15); animation: pop .6s ease;}
.ticket .left {flex: 2; padding: 26px 30px;}
.ticket .right {flex: 1; padding: 26px; text-align: center; border-left: 3px dashed #475569;}
.tiny {color: #64748b; font-size: .7rem; letter-spacing: 3px;}
.big {font-size: 4.2rem; font-weight: 800; line-height: 1.1;}
.badge {display: inline-block; padding: 5px 16px; border-radius: 999px; color: white; font-weight: 700;}
.chip {display: inline-block; margin: 4px 6px 0 0; padding: 4px 12px; border-radius: 999px;
       background: #1e293b; border: 1px solid #334155; color: #cbd5e1; font-size: .85rem;}
.tip {background: rgba(34,211,238,.07); border-left: 4px solid #22d3ee; padding: 10px 16px;
      border-radius: 8px; margin: 8px 0; color: #e2e8f0;}
@keyframes pop {from {opacity: 0; transform: translateY(18px) scale(.98);} to {opacity: 1; transform: none;}}
</style>
<div class="hero"><h1>🛡️ StayShield</h1><p>Hotel cancellation radar</p></div>
""", unsafe_allow_html=True)


def risk(p):
    if p < 0.30:
        return "LOW RISK", "#22c55e", "🟢"
    if p < 0.60:
        return "MEDIUM RISK", "#f59e0b", "🟡"
    return "HIGH RISK", "#ef4444", "🔴"


def style(fig, h=300):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font_color="#e2e8f0", height=h, margin=dict(l=10, r=10, t=50, b=10))
    return fig


def gauge(p, color):
    return style(go.Figure(go.Indicator(
        mode="gauge", value=p * 100,
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": color, "thickness": .35},
               "bgcolor": "#1e293b", "borderwidth": 0,
               "steps": [{"range": [0, 30], "color": "#14532d"},
                         {"range": [30, 60], "color": "#78350f"},
                         {"range": [60, 100], "color": "#7f1d1d"}]})), 240)


def predict(rows):
    return model.predict_proba(pd.DataFrame(rows))[:, CANCEL]


def bars(title, labels, values, base):
    fig = go.Figure(go.Bar(x=[str(l) for l in labels], y=[v * 100 for v in values],
                           marker_color=[risk(v)[1] for v in values],
                           text=[f"{v:.0%}" for v in values], textposition="outside"))
    fig.add_hline(y=base * 100, line_dash="dash", line_color="#22d3ee")
    fig.update_layout(title=title, yaxis=dict(range=[0, 115], title="Cancel %"))
    return style(fig, 320)


tab1, tab2, tab3 = st.tabs(["🎯 Scan a booking", "🧪 What-if lab", "ℹ️ About"])

with tab1:
    with st.form("booking"):
        c1, c2, c3 = st.columns(3) 
        with c1:
            st.markdown("### 🧳 The Stay")
            hotel = st.selectbox("Hotel type", ["City Hotel", "Resort Hotel"])
            month = st.selectbox("Arrival month", MONTHS, index=6)
            day = st.slider("Arrival day", 1, 31, 15)
            lead = st.number_input("Lead time (days)", 0, 700, 60)
            wk_end = st.number_input("Weekend nights", 0, 10, 1)
            wk_day = st.number_input("Week nights", 0, 20, 2)
        with c2:
            st.markdown("### 👥 The Guests")
            adults = st.number_input("Adults", 1, 10, 2)
            kids = st.number_input("Children", 0, 10, 0)
            cust = st.selectbox("Customer type", ["Transient", "Transient-Party", "Contract", "Group"])
            rep = st.selectbox("Repeated guest?", ["No", "Yes"])
            prev = st.number_input("Previous cancellations", 0, 20, 0)
        with c3:
            st.markdown("### 🎟️ The Booking")
            market = st.selectbox("Market segment", ["Online TA", "Offline TA/TO", "Groups", "Direct",
                                                     "Corporate", "Complementary", "Aviation"])
            dep = st.selectbox("Deposit type", ["No Deposit", "Non Refund", "Refundable"])
            meal = st.selectbox("Meal plan", ["BB", "HB", "FB", "SC"])
            room = st.selectbox("Room type", list("ABCDEFGHLP"))
            adr = st.number_input("Average daily rate", 0.0, 500.0, 100.0)
            req = st.slider("Special requests", 0, 5, 0)
            park = st.number_input("Parking spaces", 0, 5, 0)
            chg = st.number_input("Booking changes", 0, 20, 0)
        scan = st.form_submit_button("🛡️ Scan this booking", use_container_width=True)

    if scan:
        m = MONTHS.index(month) + 1
        d = min(day, calendar.monthrange(2017, m)[1])
        st.session_state["row"] = {
            "hotel": hotel, "lead_time": lead, "arrival_date_year": 2017,
            "arrival_date_month": month,
            "arrival_date_week_number": datetime.date(2017, m, d).isocalendar()[1],
            "arrival_date_day_of_month": d, "stays_in_weekend_nights": wk_end,
            "stays_in_week_nights": wk_day, "adults": adults, "children": kids, "babies": 0,
            "meal": meal, "market_segment": market, "distribution_channel": "TA/TO",
            "is_repeated_guest": 1 if rep == "Yes" else 0, "previous_cancellations": prev,
            "previous_bookings_not_canceled": 0, "reserved_room_type": room,
            "booking_changes": chg, "deposit_type": dep, "days_in_waiting_list": 0,
            "customer_type": cust, "adr": adr, "required_car_parking_spaces": park,
            "total_of_special_requests": req}

    if "row" in st.session_state:
        r = st.session_state["row"]
        p = predict([r])[0]
        label, color, dot = risk(p)
        nights = r["stays_in_weekend_nights"] + r["stays_in_week_nights"]
        st.markdown(f"""
<div class="ticket">
  <div class="left">
    <div class="tiny">BOOKING PASS</div>
    <h2 style="margin:6px 0">{dot} {r['hotel']}</h2>
    <span class="chip">📅 {r['arrival_date_month']} {r['arrival_date_day_of_month']}</span>
    <span class="chip">🌙 {nights} nights</span>
    <span class="chip">👥 {r['adults']} adults</span>
    <span class="chip">⏳ {r['lead_time']} days ahead</span>
    <span class="chip">💰 rate {r['adr']:,.0f}</span>
  </div>
  <div class="right">
    <div class="tiny">CANCEL CHANCE</div>
    <div class="big" style="color:{color}">{p:.0%}</div>
    <span class="badge" style="background:{color}">{label}</span>
  </div>
</div>""", unsafe_allow_html=True)

        g, t = st.columns([1, 1])
        g.plotly_chart(gauge(p, color), use_container_width=True)
        with t:
            st.markdown("#### 💡 What the hotel can do")
            tips = []
            if r["lead_time"] > 120:
                tips.append("📞 Long lead time: send a reminder closer to arrival.")
            if r["total_of_special_requests"] == 0:
                tips.append("✉️ No special requests: engage the guest (upgrade, meal offer).")
            if r["previous_cancellations"] > 0:
                tips.append("⚠️ Guest cancelled before: confirm the booking by phone.")
            if r["booking_changes"] == 0 and p >= 0.5:
                tips.append("🔁 Offer easy date changes so they rebook instead of cancelling.")
            if not tips:
                tips.append("✅ Looks stable. No action needed.")
            for x in tips:
                st.markdown(f'<div class="tip">{x}</div>', unsafe_allow_html=True)
    else:
        st.info("Fill in the booking above and press **Scan this booking**.")

with tab2:
    if "row" not in st.session_state:
        st.info("Scan a booking first, then come back to test what-if changes.")
    else:
        r = st.session_state["row"]
        base = predict([r])[0]
        st.markdown(f"Your booking: **{base:.0%}** cancel chance (dashed line). "
                    "Each chart changes **one thing** and keeps the rest the same.")

        def vary(key, values):
            return predict([{**r, key: v} for v in values])

        a, b, c = st.columns(3)
        lt = [7, 30, 90, 180, 365]
        a.plotly_chart(bars("Lead time (days)", lt, vary("lead_time", lt), base), use_container_width=True)
        rq = [0, 1, 2, 3]
        b.plotly_chart(bars("Special requests", rq, vary("total_of_special_requests", rq), base),
                       use_container_width=True)
        dp = ["No Deposit", "Non Refund", "Refundable"]
        c.plotly_chart(bars("Deposit type", dp, vary("deposit_type", dp), base), use_container_width=True)
        st.caption("Note: in this dataset, non-refundable bookings were cancelled very often. "
                   "That is a quirk of the data, not real business advice.")

with tab3:
    st.markdown("""
**StayShield** predicts whether a hotel booking will be cancelled.

- **Model:** Random Forest in a scikit-learn Pipeline (about 81% accuracy)
- **Data:** Hotel Booking Demand (Kaggle)
- **Limit:** it catches about half of real cancellations, so use it as a guide.
- **Built with:** Python, scikit-learn, Streamlit, Plotly

*Learning project. Not for real business decisions.*
""") 