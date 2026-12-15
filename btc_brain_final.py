# BTCUSD BRAIN V11 - PRO TERMINAL - Chart Main, Panels in Sidebar
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timezone

st.set_page_config(page_title="BTCUSD BRAIN", layout="wide", page_icon="🟡")

# === PRO DARK THEME - Clean, No Magazine ===
st.markdown("""
<style>
.stApp { background-color: #0B0E11; }
h1, h2, h3 { color: #EAECEF !important; }
div[data-testid="stMetric"] { background: #1E2329; border-radius: 8px; }
section[data-testid="stSidebar"] { background-color: #14181D !important; }
</style>
""", unsafe_allow_html=True)

# === LIVE TIME - Auto Refresh Every 30s ===
# This fixes locked 11am - time updates live
try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=30 * 1000, key="live_refresh")
except:
    pass

def get_json(url, headers=None):
    try:
        return requests.get(url, headers=headers, timeout=10).json()
    except:
        return None

def get_btc(interval, limit=150):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    data = get_json(url)
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]:
        df[col] = df[col].astype(float)
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    return df

# === SIDEBAR - ☰ All Panels Hidden Here, Open Only When Needed ===
with st.sidebar:
    st.markdown("## 🟡 BTCUSD BRAIN")
    st.caption("BTCUSDT • Binance Data")
    st.divider()
    view = st.radio("MENU", ["Chart", "Structure", "Liquidity", "News & Sentiment", "Overview"], index=0, label_visibility="collapsed")
    st.divider()
    st.caption("Data: Binance Vision")
    st.caption("Updated: " + datetime.now(timezone.utc).strftime("%H:%M:%S UTC"))
    if st.button("Refresh Now", use_container_width=True):
        st.rerun()

# === DATA - All Timeframes, Live ===
ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
df_w = get_btc("1w", 50)
df_d = get_btc("1d", 50)
df_4h = get_btc("4h", 100)
df_1h = get_btc("1h", 100)
df_15m = get_btc("15m", 100)
df_5m = get_btc("5m", 100)

if df_d.empty:
    st.error("Binance busy. Refresh.")
    st.stop()

price = float(ticker["lastPrice"]) if ticker else df_d.iloc[-1]["close"]
change = float(ticker["priceChangePercent"]) if ticker else 0

# === MAIN PAGE: CHART IS KING ===
if view == "Chart":
    # Top Bar - Like Binance
    c1, c2, c3, c4 = st.columns([2,1,1,1])
    c1.markdown(f"### BTC/USDT &nbsp; <span style='color:#F0B90B'>${price:,.2f}</span>", unsafe_allow_html=True)
    c2.metric("24h Change", f"{change:+.2f}%")
    c3.metric("24h High", f"${float(ticker['highPrice']):,.0f}" if ticker else "-")
    c4.metric("24h Low", f"${float(ticker['lowPrice']):,.0f}" if ticker else "-")

    # Timeframe Selector - Your Theory: W -> D -> 4H -> 1H -> 15M -> 5M
    tf = st.segmented_control("Timeframe", ["Weekly", "Daily", "4H", "1H", "15M", "5M"], default="4H")
    tf_map = {"Weekly": df_w, "Daily": df_d, "4H": df_4h, "1H": df_1h, "15M": df_15m, "5M": df_5m}
    df = tf_map[tf]

    # Bias for THIS timeframe - Separate analysis per timeframe, not overloaded
    last_close = df.iloc[-1]["close"]
    prev_high, prev_low = df.iloc[-2]["high"], df.iloc[-2]["low"]
    bias = "Bullish" if last_close > prev_high else "Bearish" if last_close < prev_low else "Ranging"
    fta_res, fta_sup = df["high"].max(), df["low"].min()

    st.caption(f"{tf} • {bias} • Resistance ${fta_res:,.0f} • Support ${fta_sup:,.0f} • Live {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")

    # Candlestick Chart - Real Candles, Clean
    fig = go.Figure(data=[go.Candlestick(
        x=df["time"], open=df["open"], high=df["high"], low=df["low"], close=df["close"],
        increasing_line_color="#0ECB81", decreasing_line_color="#F6465D",
        increasing_fill_color="#0ECB81", decreasing_fill_color="#F6465D"
    )])
    fig.add_hline(y=fta_res, line_color="#F6465D", line_dash="dot", annotation_text="Resistance")
    fig.add_hline(y=fta_sup, line_color="#0ECB81", line_dash="dot", annotation_text="Support")
    fig.update_layout(
        template="plotly_dark", height=520, margin=dict(l=0,r=0,t=10,b=0),
        xaxis_rangeslider_visible=False,
        paper_bgcolor="#0B0E11", plot_bgcolor="#0B0E11",
        font=dict(color="#EAECEF")
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption("Candles: Binance Vision • Resistance / Support: Highest / Lowest of visible range")

# === SIDEBAR PANELS - Only When Needed ===
elif view == "Structure":
    st.markdown("## Structure")
    st.markdown("### Weekly")
    st.write(f"Close ${df_w.iloc[-1]['close']:,.0f} • High ${df_w['high'].max():,.0f} • Low ${df_w['low'].min():,.0f}")
    st.markdown("### Daily")
    st.write(f"Close ${df_d.iloc[-1]['close']:,.0f} • High ${df_d['high'].max():,.0f} • Low ${df_d['low'].min():,.0f}")
    st.markdown("### 4H")
    st.write(f"Close ${df_4h.iloc[-1]['close']:,.0f} • High ${df_4h['high'].max():,.0f} • Low ${df_4h['low'].min():,.0f}")
    st.caption("Structure flows: Weekly → Daily → 4H. Higher timeframe defines bias.")

elif view == "Liquidity":
    st.markdown("## Liquidity")
    # Sweep + FTR on 4H - Logic only, no instructions
    sweeps = []
    for i in range(2, len(df_4h)):
        pl, ph = df_4h.iloc[i-1]["low"], df_4h.iloc[i-1]["high"]
        cl, ch, cc = df_4h.iloc[i]["low"], df_4h.iloc[i]["high"], df_4h.iloc[i]["close"]
        if cl < pl and cc > pl: sweeps.append(("Sweep Low", str(df_4h.iloc[i]["time"].date()), cc))
        if ch > ph and cc < ph: sweeps.append(("Sweep High", str(df_4h.iloc[i]["time"].date()), cc))
    st.markdown(f"**Sweeps (4H): {len(sweeps)}**")
    for s in sweeps[-5:]:
        st.write(f"• {s[0]} — {s[1]} — ${s[2]:,.0f}")
    st.divider()
    st.markdown("**Fail To Return (4H)**")
    ftr = "None detected"
    for i in range(10, len(df_4h)):
        fh = df_4h.iloc[i-10:i-5]["high"].max()
        sh = df_4h.iloc[i-2]["high"]
        if sh < fh*0.995 and df_4h.iloc[i]["close"] < df_4h.iloc[i-2]["close"]:
            ftr = f"High ${fh:,.0f} → Retest ${sh:,.0f} — Failed by ${fh-sh:,.0f}"
            break
    st.write(ftr)

elif view == "News & Sentiment":
    st.markdown("## News & Sentiment")
    try:
        data = requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=5", headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
        arts = data["data"]["catalogs"][0]["articles"]
        for a in arts[:5]:
            st.write(f"• {a['title']}")
            st.caption("Binance News")
    except:
        st.write("News unavailable")
    st.divider()
    try:
        fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]
        st.metric("Fear & Greed", f"{fng['value']} — {fng['value_classification']}")
        st.caption("Alternative.me • Updated hourly")
    except:
        st.write("Sentiment unavailable")

elif view == "Overview":
    st.markdown("## Overview")
    st.metric("BTC/USDT", f"${price:,.2f}", f"{change:+.2f}%")
    st.write(f"Weekly Range: ${df_w['low'].min():,.0f} — ${df_w['high'].max():,.0f}")
    st.write(f"Daily Range: ${df_d['low'].min():,.0f} — ${df_d['high'].max():,.0f}")
    st.write(f"4H Range: ${df_4h['low'].min():,.0f} — ${df_4h['high'].max():,.0f}")
    st.caption("All ranges from Binance Vision Klines.")
