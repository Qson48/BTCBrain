# BTCUSD BRAIN - FINAL - Your Method, Deployable App
# Deploy: Streamlit Cloud (Free)

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="BTCUSD BRAIN", layout="wide")
st.title("🧠 BTCUSD BRAIN - Your Method")
st.caption("Top-Down | Bias -> FTA -> Sweep / FTR / OB -> News + Sentiment | 10-15 pips risk")

def get_btc(interval, limit=200):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    try:
        data = requests.get(url, timeout=10).json()
        df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
        for col in ["open","high","low","close","volume"]:
            df[col] = df[col].astype(float)
        df["time"] = pd.to_datetime(df["time"], unit="ms")
        return df
    except:
        return pd.DataFrame()

# LOAD ALL TIMEFRAMES - Your M-D-1H-15 / W-4H-30M-5M Theory
df_daily = get_btc("1d", 50)
df_4h = get_btc("4h", 100)
df_15m = get_btc("15m", 100)

if df_daily.empty:
    st.error("Binance Vision blocked. Try again in 1 min.")
    st.stop()

# STEP 1: BIAS
daily_last = df_daily.iloc[-1]["close"]
prev_high = df_daily.iloc[-2]["high"]
prev_low = df_daily.iloc[-2]["low"]
if daily_last > prev_high:
    bias = "BULL"
elif daily_last < prev_low:
    bias = "BEAR"
else:
    bias = "RANGE"

# STEP 2: FTA
fta_res = df_daily["high"].max()
fta_sup = df_daily["low"].min()

col1, col2, col3, col4 = st.columns(4)
col1.metric("BTCUSD", f"${daily_last:,.2f}")
col2.metric("BIAS (Daily)", bias)
col3.metric("FTA Resistance", f"${fta_res:,.0f}")
col4.metric("FTA Support", f"${fta_sup:,.0f}")

# STEP 3: SWEEP + FTR
st.subheader("1. Liquidity Sweep + Fail To Return (4H)")
sweeps = []
for i in range(2, len(df_4h)):
    pl, ph = df_4h.iloc[i-1]["low"], df_4h.iloc[i-1]["high"]
    cl, ch, cc = df_4h.iloc[i]["low"], df_4h.iloc[i]["high"], df_4h.iloc[i]["close"]
    if cl < pl and cc > pl:
        sweeps.append(("BULLISH SWEEP", df_4h.iloc[i]["time"], cc))
    if ch > ph and cc < ph:
        sweeps.append(("BEARISH SWEEP", df_4h.iloc[i]["time"], cc))

if bias == "BULL":
    filtered = [s for s in sweeps if "BULLISH" in s[0]]
elif bias == "BEAR":
    filtered = [s for s in sweeps if "BEARISH" in s[0]]
else:
    filtered = []
st.write(f"Total sweeps: {len(sweeps)} | Matching your {bias} bias: {len(filtered)}")
for s in filtered[-3:]:
    st.write(f"- {s[0]} at {s[1]} - ${s[2]:,.2f}")

# FTR - Your Definition: Reach high, try again, fail, reverse inside
ftr_text = "No fresh FTR on 4H"
for i in range(10, len(df_4h)):
    first_high = df_4h.iloc[i-10:i-5]["high"].max()
    second_high = df_4h.iloc[i-2]["high"]
    if second_high < first_high * 0.995 and df_4h.iloc[i]["close"] < df_4h.iloc[i-2]["close"]:
        ftr_text = f"BEARISH FTR: 1st High ${first_high:,.0f} -> 2nd Attempt ${second_high:,.0f} FAILED by ${first_high-second_high:,.0f} -> Reversed"
        break
st.info(f"FTR: {ftr_text}")

# STEP 4: CHART
st.subheader("2. Chart - Price vs FTA")
fig = go.Figure(data=[go.Candlestick(x=df_4h["time"], open=df_4h["open"], high=df_4h["high"], low=df_4h["low"], close=df_4h["close"])])
fig.add_hline(y=fta_res, line_color="red", annotation_text="FTA Resistance")
fig.add_hline(y=fta_sup, line_color="green", annotation_text="FTA Support")
st.plotly_chart(fig, use_container_width=True)

# STEP 5: NEWS + SENTIMENT
st.subheader("3. News + Sentiment + Whales")
try:
    url = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=5"
    data = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
    arts = data["data"]["catalogs"][0]["articles"]
    for a in arts[:5]:
        st.write(f"- [BINANCE] {a['title']}")
except:
    st.write("News: Open Binance App for latest news")

try:
    fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]
    st.metric("Fear & Greed", f"{fng['value']} - {fng['value_classification']}")
except:
    st.write("Fear & Greed unavailable")

try:
    fund = requests.get("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1", timeout=10, headers={"User-Agent": "Mozilla/5.0"}).json()
    if isinstance(fund, list):
        rate = float(fund[0]["fundingRate"])*100
        st.write(f"Funding Rate: {rate:.4f}% - {'Too many Longs, whales may dump' if rate>0.05 else 'Too many Shorts, whales may pump' if rate<-0.05 else 'Neutral'}")
    else:
        st.write("Funding: Check Binance App -> Futures -> Funding Rate (Binance blocks Colab/Cloud for this endpoint)")
except:
    st.write("Funding: Check Binance App")

# FINAL DECISION
st.subheader("✅ YOUR FINAL PLAN")
if bias == "BEAR" and len(filtered)>0:
    st.success("SETUP: BEARISH - Wait for 15m Bearish OB/FVG at Resistance. SL 10-15 pips above. Target: FTA Support $40,832 zone. Check News before entry.")
elif bias == "BULL" and len(filtered)>0:
    st.success("SETUP: BULLISH - Wait for 15m Bullish OB/FVG at Support. SL 10-15 pips below. Target: FTA Resistance.")
else:
    st.warning("SETUP: NO TRADE - Bias and Sweep don't agree. Doing nothing is a trade. Wait for price to come to your deep area.")
st.caption("Built with your method: Bias -> FTA -> Sweep/FTR -> News. Not financial advice. Test with demo first.")
