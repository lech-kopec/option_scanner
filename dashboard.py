import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Options Premium Scanner", layout="wide")
st.title("💰 Options Premium Scanner Dashboard")
st.markdown("### Select promising put options to sell")

# Load results
@st.cache_data(ttl=300)
def load_results():
    try:
        df = pd.read_csv("/app/output/qualified_put_options.csv")
        return df
    except FileNotFoundError:
        st.error("No results file found. Please run the scanner first.")
        return pd.DataFrame()

df = load_results()
if df.empty:
    st.stop()

# Sidebar
st.sidebar.header("Filters")
selected_tickers = st.sidebar.multiselect(
    "Filter by Ticker", 
    options=sorted(df['Ticker'].unique()), 
    default=sorted(df['Ticker'].unique())
)

filtered_df = df[df['Ticker'].isin(selected_tickers)].copy()

st.header(f"Found {len(filtered_df)} Qualifying Opportunities")

selected_options = []

# Use 3 columns for responsive flow
cols = st.columns(3)

for i, (_, row) in enumerate(filtered_df.iterrows()):
    with cols[i % 3]:
        
        st.subheader(f"{row['Ticker']} • ${row['Strike']}")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Expiration:** {row['Expiration']} ({row['Days_to_Exp']}d)")
        with col2:
            st.write(f"**OTM:** {row['OTM_%']}%  |  **Bid:** ${row['Bid']}")
        with col3:
            st.write(f"**IV:** {row['Implied_Volatility_%']}%")

        if st.checkbox("Select", key=f"sel_{row['Ticker']}_{row['Expiration']}"):
            selected_options.append(row.to_dict())

        # 3-Year Chart
        try:
            stock = yf.Ticker(row['Ticker'])
            hist = stock.history(period="3y")
            fig = px.line(hist, x=hist.index, y='Close', title=f"{row['Ticker']} — 3Y")
            fig.add_hline(y=row['Strike'], line_dash="dash", line_color="red")
            fig.update_layout(height=340)
            st.plotly_chart(fig, use_container_width=True)
        except:
            st.caption("Chart unavailable")

        st.markdown("</div>", unsafe_allow_html=True)

# Export
st.subheader("Export Selected Options")
if st.button("💾 Export Selected to CSV", type="primary"):
    if selected_options:
        export_df = pd.DataFrame(selected_options)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        filename = f"selected_puts_{timestamp}.csv"
        export_df.to_csv(f"/app/output/{filename}", index=False)
        
        st.success(f"Exported {len(selected_options)} options")
        st.download_button("Download CSV", export_df.to_csv(index=False), filename, "text/csv")
    else:
        st.warning("No options selected")

st.sidebar.metric("Total", len(filtered_df))
st.sidebar.metric("Selected", len(selected_options))
