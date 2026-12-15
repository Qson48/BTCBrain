# BTCUSD BRAIN V10 - TRUSTWORTHY MOBILE - No Overlap, Clean Cards
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timezone

st.set_page_config(page_title="BTCUSD BRAIN", layout="centered", page_icon="🟡")

# === TRUSTWORTHY STYLE - Clean, No Overlap ===
st.markdown("""
<style>
.stApp { background-color: #0B0E11; }
h1 { color: white !important; font-size: 28px !important; }
h3 { color: #F0B90B !important; font-size: 18px !important; margin-top: 25px !important; }
div[data-testid="stMetric"] { background-color: #1E2329 !important; border-radius: 12px; border: 1px solid #2B3139; }
div[data-testid="stMetricValue"] { color: white !important; font-size: 22px !important; }
div[data-testid="stMetricLabel"] { color: #848E9C !important; }
p, li { color: #EAECEF !important; font-size: 15px !important; line-height: 1.6 !important; }
a { color: #F0B90B !important; }
hr { border-color: #2B3139 !important; }
</style>
""", unsafe_allow_html=True)

# === TOP BAR - Like Binance App ===
st.markdown("### 🟡 BTCUSD BRAIN")
st.caption("Your Method • Top-Down Analysis • BTCUSD Only • Live Data")
st.markdown("🟢 **LIVE** • Updated: " + datetime.now(timezone.utc).strftime("%H:%M:%S UTC") + " • Verified Sources Below")
if st.button("🔄 Refresh Live Data", use_container_width=True):
    st.rerun()

def get_json(url, headers=None):
    try:
        return requests.get(url, headers=headers, timeout=10).json()
    except:
        return None

def get_btc(interval, limit=100):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    data = get_json(url)
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]:
        df[col] = df[col].astype(float)
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    return df

ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
df_daily = get_btc("1d", 50)
df_4h = get_btc("4h", 100)

if df_daily.empty:
    st.error("Binance is busy. Press Refresh.")
    st.stop()

price = float(ticker["lastPrice"]) if ticker else df_daily.iloc[-1]["close"]
change = float(ticker["priceChangePercent"]) if ticker else 0

# === CARD 1: PRICE - Single Big Card, No Columns That Break ===
with st.container(border=True):
    st.markdown("#### 💰 LIVE PRICE")
    st.markdown(f"<h1 style='color:#F0B90B !important;'>${price:,.2f}</h1>", unsafe_allow_html=True)
    color = "#0ECB81" if change >= 0 else "#F6465D"
    st.markdown(f"<span style='color:{color}; font-weight:bold;'>{change:+.2f}% (24h)</span> &nbsp; • &nbsp; BTC / USDT", unsafe_allow_html=True)
    st.caption("Source: Binance Vision API • Ticker 24hr • Tap to verify ↓")
    st.link_button("🔗 Verify Price on Binance", "https://www.binance.com/en/trade/BTC_USDT", use_container_width=True)

# === CARD 2: BIAS + FTA - Stacked, Not Side By Side ===
with st.container(border=True):
    st.markdown("#### 🧭 BIAS + FTA")
    daily_last = df_daily.iloc[-1]["close"]
    prev_high, prev_low = df_daily.iloc[-2]["high"], df_daily.iloc[-2]["low"]
    bias = "BULL" if daily_last > prev_high else "BEAR" if daily_last < prev_low else "RANGE"
    fta_res, fta_sup = df_daily["high"].max(), df_daily["low"].min()
    st.metric("Bias (Daily)", bias)
    st.metric("FTA Resistance - First Wall Up", f"${fta_res:,.0f}")
    st.metric("FTA Support - First Wall Down", f"${fta_sup:,.0f}")
    st.write("Your Rule: Trade only in direction of Bias. Wait for price to reach FTA wall.")
    st.caption("Source: Binance Daily Klines")
    st.link_button("🔗 Verify Daily Data", "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=5", use_container_width=True)

# === CARD 3: SWEEP + FTR ===
with st.container(border=True):
    st.markdown("#### 🎯 SWEEP + FAIL TO RETURN")
    sweeps = []
    for i in range(2, len(df_4h)):
        pl, ph = df_4h.iloc[i-1]["low"], df_4h.iloc[i-1]["high"]
        cl, ch, cc = df_4h.iloc[i]["low"], df_4h.iloc[i]["high"], df_4h.iloc[i]["close"]
        if cl < pl and cc > pl: sweeps.append(("BULLISH SWEEP", str(df_4h.iloc[i]["time"].date()), cc))
        if ch > ph and cc < ph: sweeps.append(("BEARISH SWEEP", str(df_4h.iloc[i]["time"].date()), cc))
    filtered = [s for s in sweeps if bias in s[0][:4]] if bias in ["BULL","BEAR"] else []
    st.metric("Sweeps Matching Your Bias", f"{len(filtered)} / {len(sweeps)} total")
    for s in filtered[-3:]:
        st.write(f"• {s[0]} — {s[1]} — ${s[2]:,.2f}")
    if len(filtered)==0:
        st.write("No valid sweep. Waiting is a trade.")
    # FTR
    ftr = "No fresh FTR on 4H"
    for i in range(10, len(df_4h)):
        fh = df_4h.iloc[i-10:i-5]["high"].max()
        sh = df_4h.iloc[i-2]["high"]
        if sh < fh*0.995 and df_4h.iloc[i]["close"] < df_4h.iloc[i-2]["close"]:
            ftr = f"BEARISH FTR: 1st High ${fh:,.0f} → 2nd Attempt ${sh:,.0f} FAILED by ${fh-sh:,.0f}"
            break
    st.info(f"FTR: {ftr}")
    st.caption("Your Definition: Price tries to return to High, fails, reverses inside. Source: Binance 4H Klines")

# === CARD 4: CHART - Simple, No Tooltip Overlap ===
with st.container(border=True):
    st.markdown("#### 📈 CHART - Price vs FTA Walls")
    chart_df = df_4h.set_index("time")[["close"]].copy()
    chart_df.columns = ["BTC Price"]
    st.line_chart(chart_df, height=220)
    st.caption(f"Top Wall: ${fta_res:,.0f} • Bottom Wall: ${fta_sup:,.0f} • Source: Binance 4H")

# === CARD 5: NEWS - Clean List ===
with st.container(border=True):
    st.markdown("#### 📰 NEWS - Binance")
    try:
        data = requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=5", headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
        arts = data["data"]["catalogs"][0]["articles"]
        for a in arts[:4]:
            st.write(f"• {a['title']}")
    except:
        st.write("News temporarily unavailable. Check Binance App.")
    st.link_button("🔗 Open Binance News", "https://www.binance.com/en/news", use_container_width=True)

# === CARD 6: SENTIMENT + WHALES - Stacked, No Overlap ===
with st.container(border=True):
    st.markdown("#### 😨 SENTIMENT + 🐋 WHALES")
    try:
        fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]
        st.metric("Fear & Greed", f"{fng['value']} - {fng['value_classification']}")
        st.caption("0-25 = Extreme Fear: Don't sell bottom. 75-100 = Extreme Greed: Don't buy top.")
        st.link_button("🔗 Verify Fear & Greed", "https://alternative.me/crypto/fear-and-greed-index/", use_container_width=True)
    except:
        st.write("Fear & Greed unavailable")
    st.divider()
    st.write("**Funding Rate (Whales):** Check Binance App → Futures → Funding. If >0.05% too many Longs, if <-0.05% too many Shorts.")
    st.link_button("🔗 Check Funding on Binance", "https://www.binance.com/en/futures/BTCUSDT", use_container_width=True)

# === CARD 7: FINAL PLAN ===
with st.container(border=True):
    st.markdown("#### ✅ YOUR FINAL PLAN")
    if bias == "BEAR" and len(filtered)>0:
        st.success(f"BEARISH SETUP — Wait for 15m Bearish OB/FVG at Resistance. SL 10-15 pips above. Target: FTA Support ${fta_sup:,.0f}.")
    elif bias == "BULL" and len(filtered)>0:
        st.success(f"BULLISH SETUP — Wait for 15m Bullish OB/FVG at Support. SL 10-15 pips below. Target: FTA Resistance ${fta_res:,.0f}.")
    else:
        st.warning("NO TRADE — Bias and Sweep don't agree. Doing nothing is a trade. Wait for price to come to your deep area.")
    st.caption("Built with your method. All data linked to source. Not financial advice. Test on demo first.")

st.markdown("---")
st.caption("BTCUSD BRAIN V10 • Made by you • Data: Binance Vision, Binance News, Alternative.me • Last checked: " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
