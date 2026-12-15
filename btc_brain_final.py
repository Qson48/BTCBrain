# BTCUSD BRAIN V9 - BINANCE STYLE PANELS - Real-Time + Source Links
import streamlit as st
import requests
import pandas as pd
import time

st.set_page_config(page_title="BTCUSD BRAIN | Binance Style", layout="wide")

# === BINANCE DARK THEME ===
st.markdown("""
<style>
.stApp { background-color: #0B0E11; color: #EAECEF; }
h1, h2, h3 { color: #F0B90B !important; }
div[data-testid="stMetric"] { background-color: #1E2329; border: 1px solid #2B3139; border-radius: 10px; padding: 10px; }
div[data-testid="stMetricLabel"] { color: #848E9C !important; }
div[data-testid="stMetricValue"] { color: #F0B90B !important; }
.stInfo { background-color: #1E2329; border-left: 4px solid #F0B90B; }
.stSuccess { background-color: #0E2A1D; }
.stWarning { background-color: #2A1D0E; }
a { color: #F0B90B !important; }
</style>
""", unsafe_allow_html=True)

# === HEADER - BINANCE TICKER ===
col_logo, col_refresh = st.columns([4,1])
with col_logo:
    st.markdown("## 🟡 BTCUSD BRAIN <span style='font-size:14px;color:#848E9C'>| YOUR METHOD | TOP-DOWN</span>", unsafe_allow_html=True)
with col_refresh:
    if st.button("🔄 Refresh Live"):
        st.rerun()

# === REAL-TIME DATA - With Sources ===
def get_json(url, headers=None):
    try:
        return requests.get(url, headers=headers, timeout=10).json()
    except:
        return None

def get_btc(interval, limit=200):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    data = get_json(url)
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]:
        df[col] = df[col].astype(float)
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    return df

# Real-time ticker - Binance 24hr
ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
df_daily = get_btc("1d", 50)
df_4h = get_btc("4h", 100)
df_15m = get_btc("15m", 100)

if df_daily.empty:
    st.error("Binance Vision busy. Press Refresh.")
    st.stop()

price = float(ticker["lastPrice"]) if ticker else df_daily.iloc[-1]["close"]
change_24h = float(ticker["priceChangePercent"]) if ticker else 0
high_24h = float(ticker["highPrice"]) if ticker else 0
low_24h = float(ticker["lowPrice"]) if ticker else 0
vol_24h = float(ticker["volume"]) if ticker else 0

# === PANEL 1: BINANCE TOP TICKER ===
st.markdown("### 📊 PANEL 1: LIVE TICKER — [Source: Binance Vision API](https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT)")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("BTCUSD PRICE", f"${price:,.2f}", f"{change_24h:+.2f}% 24h")
c2.metric("24H HIGH", f"${high_24h:,.2f}")
c3.metric("24H LOW", f"${low_24h:,.2f}")
c4.metric("24H VOLUME", f"{vol_24h:,.0f} BTC")
c5.metric("LAST UPDATE", pd.Timestamp.now().strftime("%H:%M:%S"))
st.caption("Source: Binance Vision → data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT | Updates on Refresh")

# === PANEL 2: BIAS + FTA ===
daily_last = df_daily.iloc[-1]["close"]
prev_high, prev_low = df_daily.iloc[-2]["high"], df_daily.iloc[-2]["low"]
bias = "BULL" if daily_last > prev_high else "BEAR" if daily_last < prev_low else "RANGE"
fta_res, fta_sup = df_daily["high"].max(), df_daily["low"].min()

st.markdown("### 🧭 PANEL 2: BIAS + FTA — [Source: Binance Daily Klines](https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d)")
b1, b2, b3, b4 = st.columns(4)
b1.metric("BIAS (Daily)", bias)
b2.metric("Daily Close", f"${daily_last:,.2f}")
b3.metric("FTA Resistance (Wall Up)", f"${fta_res:,.0f}")
b4.metric("FTA Support (Wall Down)", f"${fta_sup:,.0f}")
st.caption("Your Rule: Bias from Daily. FTA = Daily High/Low. Price must hit FTA before reversal. Source: Binance Daily Klines")

# === PANEL 3: SWEEP + FTR ===
st.markdown("### 🎯 PANEL 3: SWEEP + FAIL TO RETURN (4H) — [Source: Binance 4H Klines](https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=4h)")
sweeps = []
for i in range(2, len(df_4h)):
    pl, ph = df_4h.iloc[i-1]["low"], df_4h.iloc[i-1]["high"]
    cl, ch, cc = df_4h.iloc[i]["low"], df_4h.iloc[i]["high"], df_4h.iloc[i]["close"]
    if cl < pl and cc > pl: sweeps.append(("BULLISH SWEEP", df_4h.iloc[i]["time"], cc))
    if ch > ph and cc < ph: sweeps.append(("BEARISH SWEEP", df_4h.iloc[i]["time"], cc))
filtered = [s for s in sweeps if bias in s[0][:4]] if bias in ["BULL","BEAR"] else []
s1, s2 = st.columns(2)
s1.metric("Total Sweeps Found", len(sweeps))
s2.metric(f"Sweeps Matching {bias} Bias", len(filtered))
for s in filtered[-3:]:
    st.write(f"✅ {s[0]} at {s[1]} — ${s[2]:,.2f} — [Verify on Binance](https://www.binance.com/en/trade/BTC_USDT)")

# FTR - Your Definition
ftr_text = "No fresh FTR on 4H — Wait"
for i in range(10, len(df_4h)):
    fh = df_4h.iloc[i-10:i-5]["high"].max()
    sh = df_4h.iloc[i-2]["high"]
    if sh < fh*0.995 and df_4h.iloc[i]["close"] < df_4h.iloc[i-2]["close"]:
        ftr_text = f"BEARISH FTR: 1st High ${fh:,.0f} → 2nd Attempt ${sh:,.0f} FAILED by ${fh-sh:,.0f} → Reversed Inside"
        break
st.info(f"FTR: {ftr_text}")
st.caption("Your Definition: Price reaches High → Tries again → Fails to reach → Reverses inside. Source: Binance 4H Klines")

# === PANEL 4: CHART ===
st.markdown("### 📈 PANEL 4: CHART — Price vs FTA — [Source: Binance 4H](https://www.binance.com/en/trade/BTC_USDT)")
chart_df = df_4h.set_index("time")[["close"]].copy()
chart_df["FTA Resistance"] = fta_res
chart_df["FTA Support"] = fta_sup
st.line_chart(chart_df)
st.caption("Red/Grey lines = FTA Walls. Price bounces between them. Source: Binance Vision Klines")

# === PANEL 5: NEWS + SENTIMENT + WHALES (3 Columns Like Binance) ===
st.markdown("### 📰 PANEL 5: NEWS + SENTIMENT + WHALES — Real-Time")
n1, n2, n3 = st.columns(3)

with n1:
    st.markdown("**NEWS — Binance**")
    try:
        data = requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=5", headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
        arts = data["data"]["catalogs"][0]["articles"]
        for a in arts[:5]:
            st.markdown(f"- [{a['title'][:80]}](https://www.binance.com/en/news)")
    except:
        st.write("News: Check Binance App")
    st.caption("[Source: Binance News API](https://www.binance.com/en/news)")

with n2:
    st.markdown("**SENTIMENT — Fear & Greed**")
    try:
        fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]
        st.metric("Fear & Greed", f"{fng['value']} - {fng['value_classification']}")
        st.write("0-25 = Extreme Fear → Don't sell bottom | 75-100 = Extreme Greed → Don't buy top")
    except:
        st.write("Unavailable")
    st.caption("[Source: Alternative.me Fear & Greed](https://alternative.me/crypto/fear-and-greed-index/)")

with n3:
    st.markdown("**WHALES — Funding Rate**")
    try:
        fund = requests.get("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1", timeout=10, headers={"User-Agent": "Mozilla/5.0"}).json()
        if isinstance(fund, list):
            rate = float(fund[0]["fundingRate"])*100
            st.metric("Funding Rate", f"{rate:.4f}%")
            st.write(" >0.05% = Too many Longs, whales may dump | <-0.05% = Too many Shorts, whales may pump")
        else:
            st.write("Blocked on Cloud. Check Binance App → Futures → Funding")
    except:
        st.write("Check Binance App")
    st.caption("[Source: Binance Futures API](https://www.binance.com/en/futures/BTCUSDT)")

# === PANEL 6: FINAL PLAN ===
st.markdown("### ✅ PANEL 6: YOUR FINAL PLAN — Your Method")
if bias == "BEAR" and len(filtered)>0:
    st.success(f"SETUP: BEARISH — Wait for 15m Bearish OB/FVG at Resistance. SL 10-15 pips above. Target: FTA Support ${fta_sup:,.0f}. Check News before entry.")
elif bias == "BULL" and len(filtered)>0:
    st.success(f"SETUP: BULLISH — Wait for 15m Bullish OB/FVG at Support. SL 10-15 pips below. Target: FTA Resistance ${fta_res:,.0f}.")
else:
    st.warning("SETUP: NO TRADE — Bias and Sweep don't agree. Doing nothing is a trade. Wait for price to come to your deep area.")
st.caption("All data linked to source. Not financial advice. Test with demo. Built with your Top-Down Method: Bias → FTA → Sweep/FTR → News.")
