"""Food Delivery Dashboard (Streamlit) - restaurant themed background.

Run:
    pip install -r requirements.txt
    streamlit run app.py
"""
import base64
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Food Delivery Dashboard", page_icon="🍽️", layout="wide")

HERE = Path(__file__).parent
# Uses the first CSV found next to app.py (either name works).
DEFAULT_CSV = next(
    (HERE / n for n in ("food_delivery1_clean.csv", "food_delivery_clean.csv") if (HERE / n).exists()),
    HERE / "food_delivery1_clean.csv",
)
LOCAL_BG = HERE / "background.jpg"  # optional: put your own restaurant photo here

# Free restaurant photo (loaded by your browser). Used only if background.jpg is absent.
REMOTE_BG = (
    "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4"
    "?auto=format&fit=crop&w=1920&q=60"
)

# ---------------------------------------------------------------- background
def background_css(image_url: str) -> str:
    """Restaurant photo with a warm dark overlay + readable glass cards."""
    return f"""
    <style>
    .stApp {{
        background:
            linear-gradient(rgba(25, 12, 6, 0.78), rgba(25, 12, 6, 0.86)),
            url("{image_url}"),
            linear-gradient(135deg, #3b1d0e 0%, #7a3b12 50%, #c8641c 100%);
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    [data-testid="stHeader"] {{ background: transparent; }}
    [data-testid="stSidebar"] > div:first-child {{
        background: rgba(30, 14, 6, 0.88);
        backdrop-filter: blur(6px);
    }}
    h1, h2, h3, h4, p, label, span, div, li {{ color: #fff3e0; }}
    h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif; letter-spacing: .5px; }}
    [data-testid="stMetric"] {{
        background: rgba(255, 243, 224, 0.10);
        border: 1px solid rgba(255, 183, 77, 0.45);
        border-radius: 14px;
        padding: 14px 18px;
        backdrop-filter: blur(4px);
    }}
    [data-testid="stMetricValue"] {{ color: #ffb74d; }}
    [data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{
        background: rgba(255, 243, 224, 0.07);
        border-radius: 14px;
        padding: 6px;
    }}
    .stTabs [data-baseweb="tab"] {{ color: #fff3e0; }}
    </style>
    """


def get_bg_url() -> str:
    if LOCAL_BG.exists():
        b64 = base64.b64encode(LOCAL_BG.read_bytes()).decode()
        return f"data:image/jpeg;base64,{b64}"
    return REMOTE_BG


st.markdown(background_css(get_bg_url()), unsafe_allow_html=True)

# --------------------------------------------------------------------- data
@st.cache_data
def load_data(source) -> pd.DataFrame:
    df = pd.read_csv(source)
    df["City"] = df["City"].str.strip().str.title()
    df["Time_Slot"] = df["Time_Slot"].str.strip().str.title()  # DINNER -> Dinner
    df["Status"] = df["Status"].str.strip().str.title()
    return df


st.title("🍽️ Food Delivery Dashboard")
st.caption("Karachi • Lahore • Islamabad — delivery time, orders & revenue")

with st.sidebar:
    st.header("🔎 Filters")
    upload = st.file_uploader("Apni CSV upload karein (optional)", type="csv")

source = upload if upload is not None else DEFAULT_CSV
if upload is None and not DEFAULT_CSV.exists():
    st.error("food_delivery1_clean.csv is app.py ke saath rakhein ya sidebar se upload karein.")
    st.stop()

df = load_data(source)

with st.sidebar:
    cities = st.multiselect("City", sorted(df["City"].unique()), default=sorted(df["City"].unique()))
    slots = st.multiselect("Time slot", sorted(df["Time_Slot"].unique()), default=sorted(df["Time_Slot"].unique()))
    status = st.multiselect("Status", sorted(df["Status"].unique()), default=sorted(df["Status"].unique()))
    drop_zero = st.checkbox("Order_Amount = 0 wale orders hata dein", value=True)
    drop_outlier = st.checkbox("Bohat bade amounts (outliers) hata dein", value=True)

view = df[df["City"].isin(cities) & df["Time_Slot"].isin(slots) & df["Status"].isin(status)]
if drop_zero:
    view = view[view["Order_Amount"] > 0]
if drop_outlier:
    q1, q3 = df["Order_Amount"].quantile([0.25, 0.75])
    view = view[view["Order_Amount"] <= q3 + 3 * (q3 - q1)]

if view.empty:
    st.warning("In filters ke saath koi data nahi mila.")
    st.stop()

# ------------------------------------------------------------------ metrics
delivered = view[view["Status"] == "Delivered"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Orders", f"{len(view):,}")
c2.metric("Avg Delivery (min)", f"{delivered['Delivery_Min'].mean():.1f}" if len(delivered) else "—")
c3.metric("Revenue (Delivered)", f"Rs {delivered['Order_Amount'].sum():,.0f}")
c4.metric("Cancel Rate", f"{(view['Status'] == 'Cancelled').mean() * 100:.1f}%")

# ------------------------------------------------------------------- charts
PALETTE = ["#ffb74d", "#ef5350", "#8bc34a", "#4fc3f7"]


def style(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#fff3e0",
        margin=dict(l=10, r=10, t=50, b=10),
    )
    fig.update_xaxes(gridcolor="rgba(255,243,224,.15)")
    fig.update_yaxes(gridcolor="rgba(255,243,224,.15)")
    return fig


tab1, tab2, tab3, tab4 = st.tabs(["⏱️ Delivery Time", "💰 Revenue", "📋 Data", "ℹ️ About"])

with tab1:
    a, b = st.columns(2)
    avg_city = delivered.groupby("City", as_index=False)["Delivery_Min"].mean()
    a.plotly_chart(
        style(px.bar(avg_city, x="City", y="Delivery_Min", color="City",
                     color_discrete_sequence=PALETTE, title="Average delivery time by city")),
        width="stretch",
    )
    b.plotly_chart(
        style(px.box(delivered, x="Time_Slot", y="Delivery_Min", color="Time_Slot",
                     color_discrete_sequence=PALETTE, title="Delivery time by time slot")),
        width="stretch",
    )

with tab2:
    a, b = st.columns(2)
    rev = delivered.groupby(["City", "Time_Slot"], as_index=False)["Order_Amount"].sum()
    a.plotly_chart(
        style(px.bar(rev, x="City", y="Order_Amount", color="Time_Slot", barmode="group",
                     color_discrete_sequence=PALETTE, title="Revenue by city & time slot")),
        width="stretch",
    )
    b.plotly_chart(
        style(px.pie(view, names="Status", hole=0.5,
                     color_discrete_sequence=["#8bc34a", "#ef5350"], title="Delivered vs Cancelled")),
        width="stretch",
    )
    st.plotly_chart(
        style(px.scatter(delivered, x="Delivery_Min", y="Order_Amount", color="City",
                         color_discrete_sequence=PALETTE, title="Order amount vs delivery time")),
        width="stretch",
    )

with tab3:
    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button("⬇️ Filtered CSV download", view.to_csv(index=False).encode(),
                       "filtered_orders.csv", "text/csv")

with tab4:
    # Shows README.md inside the app (edit the file and the tab updates).
    readme = HERE / "README.md"
    st.markdown(readme.read_text(encoding="utf-8") if readme.exists() else "README.md not found.")
