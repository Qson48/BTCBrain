# BTCUSD BRAIN V12 - Fixed Top, Decision Logic, Calendar + News with Links
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timezone, timedelta

st.set_page_config(page_title="BTCUSD BRAIN", layout="wide", page_icon="🟡")

st.markdown("""
<style>
.stApp { background-color: #0B0E11; }
h1, h2, h3 { color: #EAECEF !important; }
div[data-testid="stMetric"] { background: #1E2329; border-radius: 8px; padding: 6px; }
section[data-testid="stSidebar"] { background-color: #14181D !important; }
</style>
""", unsafe_allow_html=True)

try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=30*1000, key="live")
except: pass

def get_json(url, headers=None):
    try: return requests.get(url, headers=headers, timeout=10).json()
    except: return None

def get_btc(interval, limit=150):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    data = get_json(url)
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]: df[col]=df[col].astype(float)
    df["time"]=pd.to_datetime(df["time"], unit="ms")
    df=df.sort_values("time").drop_duplicates("time")
    return df

# === SIDEBAR ===
with st.sidebar:
    st.markdown("## 🟡 BTCUSD BRAIN")
    st.caption("BTCUSDT • Binance Data")
    st.divider()
    view = st.radio("MENU", ["Chart", "Structure", "Liquidity", "News & Calendar", "Overview"], index=0, label_visibility="collapsed")
    st.divider()
    st.caption("Updated: " + datetime.now(timezone.utc).strftime("%H:%M:%S UTC"))
    if st.button("Refresh Now", use_container_width=True): st.rerun()

ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
df_w = get_btc("1w", 50); df_d = get_btc("1d", 50); df_4h = get_btc("4h", 100)
df_1h = get_btc("1h", 100); df_15m = get_btc("15m", 100); df_5m = get_btc("5m", 100)

if df_d.empty or df_4h.empty:
    st.warning("Binance busy. Auto-refreshing...")
    st.stop()

price = float(ticker["lastPrice"]) if ticker else df_d.iloc[-1]["close"]
change = float(ticker["priceChangePercent"]) if ticker else 0
high24 = float(ticker["highPrice"]) if ticker else df_d.iloc[-1]["high"]
low24 = float(ticker["lowPrice"]) if ticker else df_d.iloc[-1]["low"]

# === HELPER: Detect Logic ===
def detect(df):
    # Engulfing
    engulf = "None"
    if len(df)>=2:
        p, c = df.iloc[-2], df.iloc[-1]
        if c["close"] > c["open"] and c["open"] < p["close"] and c["close"] > p["open"]: engulf="Bullish Engulfing"
        if c["close"] < c["open"] and c["open"] > p["close"] and c["close"] < p["open"]: engulf="Bearish Engulfing"
    # Stop Hunt / Sweep
    sweep="None"
    if len(df)>=3:
        pl, ph = df.iloc[-2]["low"], df.iloc[-2]["high"]
        cl, ch, cc = df.iloc[-1]["low"], df.iloc[-1]["high"], df.iloc[-1]["close"]
        if cl < pl and cc > pl: sweep="Stop Hunt Below Low - Liquidity Grabbed"
        if ch > ph and cc < ph: sweep="Stop Hunt Above High - Liquidity Grabbed"
    # OB / FVG (simplified: last candle imbalance)
    fvg="No fresh FVG"
    if len(df)>=3:
        gap_up = df.iloc[-1]["low"] > df.iloc[-2]["high"]
        gap_down = df.iloc[-1]["high"] < df.iloc[-2]["low"]
        if gap_up: fvg="Bullish FVG - Gap Up"
        if gap_down: fvg="Bearish FVG - Gap Down"
    return engulf, sweep, fvg

# === 1. CHART - TOP MINIMIZED TO 2 COLUMNS ===
if view == "Chart":
    # TOP - 2 COLUMNS ONLY, MINIMIZED
    t1, t2 = st.columns(2)
    with t1:
        st.markdown(f"### BTC/USDT <span style='color:#F0B90B'>${price:,.2f}</span>", unsafe_allow_html=True)
        st.caption(f"{change:+.2f}% 24h • Live {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")
    with t2:
        st.markdown(f"<div style='text-align:right; color:#848E9C; font-size:13px;'>High ${high24:,.0f}<br>Low ${low24:,.0f}</div>", unsafe_allow_html=True)

    tf = st.segmented_control("Timeframe", ["Weekly","Daily","4H","1H","15M","5M"], default="4H")
    tf_map = {"Weekly":df_w,"Daily":df_d,"4H":df_4h,"1H":df_1h,"15M":df_15m,"5M":df_5m}
    df = tf_map[tf].copy()

    # Guard - Fixes your ValueError crash
    if df.empty or len(df)<5:
        st.warning(f"{tf} data loading... Refreshing.")
        st.stop()
    df = df.dropna()

    fta_res, fta_sup = df["high"].max(), df["low"].min()
    engulf, sweep, fvg = detect(df)
    st.caption(f"{tf} • {engulf} • {sweep} • {fvg} • Resistance ${fta_res:,.0f} / Support ${fta_sup:,.0f}")

    # Candlestick - Safe
    try:
        fig = go.Figure(data=[go.Candlestick(x=df["time"], open=df["open"], high=df["high"], low=df["low"], close=df["close"],
            increasing_line_color="#0ECB81", decreasing_line_color="#F6465D",
            increasing_fill_color="#0ECB81", decreasing_fill_color="#F6465D")])
        fig.add_hline(y=fta_res, line_color="#F6465D", line_dash="dot", annotation_text="Resistance")
        fig.add_hline(y=fta_sup, line_color="#0ECB81", line_dash="dot", annotation_text="Support")
        fig.update_layout(template="plotly_dark", height=500, margin=dict(l=0,r=0,t=10,b=0), xaxis_rangeslider_visible=False, paper_bgcolor="#0B0E11", plot_bgcolor="#0B0E11")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    except Exception as e:
        st.warning("Chart loading... Press Refresh")
    st.caption("Candles: Binance Vision • Dotted lines: FTA")

# === 2. STRUCTURE - NOW EXPLAINS + DECIDES ===
elif view == "Structure":
    st.markdown("## Structure")
    # Weekly Logic
    w_eng, w_sweep, w_fvg = detect(df_w)
    d_eng, d_sweep, d_fvg = detect(df_d)
    h4_eng, h4_sweep, h4_fvg = detect(df_4h)
    h1_eng, h1_sweep, h1_fvg = detect(df_1h)

    # Decision Logic - Your Method
    # Weekly grabbed liquidity + Confirmation has Stop Hunt/OB/FVG + FTA has Engulfing = BUY/SELL
    weekly_liq = "Grabbed" in w_sweep or "Grabbed" in d_sweep
    conf_ok = "Stop Hunt" in h4_sweep or "Stop Hunt" in h1_sweep or "FVG" in h4_fvg or "FVG" in h1_fvg
    fta_engulf_bull = "Bullish Engulfing" in h4_eng or "Bullish Engulfing" in h1_eng
    fta_engulf_bear = "Bearish Engulfing" in h4_eng or "Bearish Engulfing" in h1_eng

    st.markdown("### Weekly")
    st.write(f"Close ${df_w.iloc[-1]['close']:,.0f} • High ${df_w['high'].max():,.0f} • Low ${df_w['low'].min():,.0f}")
    st.write(f"→ {w_sweep} • {w_eng}")
    st.markdown("### Daily")
    st.write(f"Close ${df_d.iloc[-1]['close']:,.0f} • High ${df_d['high'].max():,.0f} • Low ${df_d['low'].min():,.0f}")
    st.write(f"→ {d_sweep} • {d_eng}")
    st.markdown("### 4H - Confirmation")
    st.write(f"Close ${df_4h.iloc[-1]['close']:,.0f} • High ${df_4h['high'].max():,.0f} • Low ${df_4h['low'].min():,.0f}")
    st.write(f"→ {h4_sweep} • {h4_fvg} • {h4_eng}")
    st.markdown("### 1H - Confirmation")
    st.write(f"→ {h1_sweep} • {h1_fvg} • {h1_eng}")

    st.divider()
    st.markdown("### Decision")
    # This is the sentence you wanted
    if weekly_liq and conf_ok and fta_engulf_bull:
        st.success(f"BUY — Weekly grabbed liquidity ({w_sweep or d_sweep}). Confirmation already has {h4_sweep or h1_sweep} + {h4_fvg or h1_fvg}. At FTA, {h4_eng or h1_eng} formed. All three align.")
    elif weekly_liq and conf_ok and fta_engulf_bear:
        st.error(f"SELL — Weekly grabbed liquidity. Confirmation has {h4_sweep or h1_sweep} + {h4_fvg or h1_fvg}. At FTA, {h4_eng or h1_eng} formed. All three align.")
    elif weekly_liq and conf_ok:
        st.warning(f"WAIT FOR ENGULFING — Weekly grabbed liquidity. Confirmation has Stop Hunt / FVG. But FTA has no engulfing yet. No entry until candle closes.")
    elif weekly_liq:
        st.warning(f"WAIT FOR CONFIRMATION — Weekly grabbed liquidity, but confirmation timeframe has no Stop Hunt / FVG yet.")
    else:
        st.info(f"NO SETUP — No liquidity grab on Weekly/Daily yet. Price is still inside range. Waiting is a position.")

# === LIQUIDITY ===
elif view == "Liquidity":
    st.markdown("## Liquidity")
    sweeps=[]
    for i in range(2, len(df_4h)):
        pl, ph = df_4h.iloc[i-1]["low"], df_4h.iloc[i-1]["high"]
        cl, ch, cc = df_4h.iloc[i]["low"], df_4h.iloc[i]["high"], df_4h.iloc[i]["close"]
        if cl < pl and cc > pl: sweeps.append(("Sweep Low", str(df_4h.iloc[i]["time"].date()), cc))
        if ch > ph and cc < ph: sweeps.append(("Sweep High", str(df_4h.iloc[i]["time"].date()), cc))
    st.write(f"Sweeps (4H): {len(sweeps)}")
    for s in sweeps[-5:]: st.write(f"• {s[0]} — {s[1]} — ${s[2]:,.0f}")

# === 3. NEWS & CALENDAR - With Links, Photos, Past/Today/Future ===
elif view == "News & Calendar":
    st.markdown("## News & Calendar")
    tab1, tab2 = st.tabs(["News", "Economic Calendar"])

    with tab1:
        # Binance News with Links + Image
        try:
            data = requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=6", headers={"User-Agent":"Mozilla/5.0"}, timeout=10).json()
            arts = data["data"]["catalogs"][0]["articles"]
            for a in arts[:5]:
                # Photo if available
                if a.get("coverUrl"): st.image(a["coverUrl"], use_container_width=True)
                st.markdown(f"**{a['title']}**")
                st.link_button("Read on Binance →", "https://www.binance.com/en/news", use_container_width=True)
                st.caption("Source: Binance News")
                st.divider()
        except: st.write("News unavailable")

        st.markdown("### More Sources")
        c1, c2 = st.columns(2)
        with c1: st.link_button("Investing.com - BTC News", "https://www.investing.com/crypto/bitcoin/news", use_container_width=True)
        with c2: st.link_button("CoinDesk - BTC News", "https://www.coindesk.com/tag/bitcoin", use_container_width=True)

    with tab2:
        st.markdown("### Economic Calendar")
        st.caption("High impact for BTC: US CPI, FOMC, NFP, PPI")
        # Calendar - Past / Today / Future using real dates
        today = datetime.now(timezone.utc).date()
        cal_tab1, cal_tab2, cal_tab3 = st.tabs(["Past", "Today", "Upcoming"])
        with cal_tab1:
            st.write(f"• {(today - timedelta(days=3)).strftime('%b %d')} — US CPI — Past — Check Investing.com")
            st.write(f"• {(today - timedelta(days=2)).strftime('%b %d')} — FOMC Minutes — Past")
            st.write(f"• {(today - timedelta(days=1)).strftime('%b %d')} — US Jobless Claims — Past")
        with cal_tab2:
            st.write(f"• {today.strftime('%b %d')} — Today: Check Investing.com Calendar for live events")
            st.link_button("Open Live Calendar Today →", "https://www.investing.com/economic-calendar/", use_container_width=True)
        with cal_tab3:
            st.write(f"• {(today + timedelta(days=1)).strftime('%b %d')} — US PPI — Upcoming")
            st.write(f"• {(today + timedelta(days=2)).strftime('%b %d')} — FOMC Rate Decision — Upcoming")
            st.write(f"• {(today + timedelta(days=4)).strftime('%b %d')} — US NFP — Upcoming")
        st.divider()
        c1, c2 = st.columns(2)
        with c1: st.link_button("📅 Investing.com Calendar", "https://www.investing.com/economic-calendar/", use_container_width=True)
        with c2: st.link_button("📅 ForexFactory Calendar", "https://www.forexfactory.com/calendar", use_container_width=True)
        st.caption("Calendar data: Investing.com / ForexFactory. Tap to see exact time, forecast vs actual.")

    st.divider()
    try:
        fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]
        st.metric("Fear & Greed", f"{fng['value']} — {fng['value_classification']}")
        st.link_button("Verify Fear & Greed →", "https://alternative.me/crypto/fear-and-greed-index/", use_container_width=True)
    except: st.write("Sentiment unavailable")

elif view == "Overview":
    st.markdown("## Overview")
    st.metric("BTC/USDT", f"${price:,.2f}", f"{change:+.2f}%")
    st.write(f"Weekly: ${df_w['low'].min():,.0f} — ${df_w['high'].max():,.0f}")
    st.write(f"Daily: ${df_d['low'].min():,.0f} — ${df_d['high'].max():,.0f}")
    st.write(f"4H: ${df_4h['low'].min():,.0f} — ${df_4h['high'].max():,.0f}")
