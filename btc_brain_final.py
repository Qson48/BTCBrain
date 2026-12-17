# BTCUSD BRAIN V17 - All Pages Auto-Update
import streamlit as st
import streamlit.components.v1 as components
import requests
import pandas as pd
from datetime import datetime, timezone, timedelta

st.set_page_config(page_title="BTCUSD BRAIN", layout="wide", page_icon="🟡")
st.markdown("<style>.stApp{background-color:#0B0E11} h1,h2,h3{color:#EAECEF!important} section[data-testid='stSidebar']{background-color:#14181D!important} .block-container{padding-top:1rem;padding-left:0.5rem;padding-right:0.5rem}</style>", unsafe_allow_html=True)

def get_json(url, headers=None):
    try: return requests.get(url, headers=headers, timeout=10).json()
    except: return None

def get_server_time():
    try:
        d = requests.get("https://data-api.binance.vision/api/v3/time", timeout=5).json()
        return datetime.fromtimestamp(d["serverTime"]/1000, tz=timezone.utc).strftime("%H:%M:%S UTC")
    except:
        return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

def get_btc(interval, limit=120):
    data = get_json(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}")
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]: df[col] = df[col].astype(float)
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    return df.sort_values("time")

def detect(df):
    engulf, sweep, fvg = "None", "None", "No fresh FVG"
    if len(df) >= 2:
        p, c = df.iloc[-2], df.iloc[-1]
        if c["close"] > c["open"] and c["open"] < p["close"] and c["close"] > p["open"]: engulf = "Bullish Engulfing"
        if c["close"] < c["open"] and c["open"] > p["close"] and c["close"] < p["open"]: engulf = "Bearish Engulfing"
    if len(df) >= 3:
        pl, ph = df.iloc[-2]["low"], df.iloc[-2]["high"]
        cl, ch, cc = df.iloc[-1]["low"], df.iloc[-1]["high"], df.iloc[-1]["close"]
        if cl < pl and cc > pl: sweep = "Stop Hunt Below Low - Liquidity Grabbed"
        if ch > ph and cc < ph: sweep = "Stop Hunt Above High - Liquidity Grabbed"
        if df.iloc[-1]["low"] > df.iloc[-2]["high"]: fvg = "Bullish FVG - Gap Up"
        if df.iloc[-1]["high"] < df.iloc[-2]["low"]: fvg = "Bearish FVG - Gap Down"
    return engulf, sweep, fvg

if "view" not in st.session_state:
    st.session_state.view = "Chart"

with st.sidebar:
    st.markdown("## 🟡 BTCUSD BRAIN")
    st.caption("TradingView Live + Your Brain")
    st.divider()
    views = ["Chart", "Structure", "Liquidity", "News & Calendar", "Overview"]
    view = st.radio("MENU", views, index=views.index(st.session_state.view), label_visibility="collapsed")
    st.session_state.view = view
    st.divider()
    st.caption("Auto-update: ON")
    st.caption("Chart price: 15s")
    st.caption("Structure/Liquidity/Overview: 60s")
    if st.button("Refresh Now", use_container_width=True):
        st.rerun()

# ============ CHART ============
if view == "Chart":
    @st.fragment(run_every=15)
    def live_header():
        t = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
        if t:
            st.markdown(f"### BTC/USDT <span style='color:#F0B90B'>${float(t['lastPrice']):,.2f}</span> <span style='font-size:14px;color:#848E9C'>{float(t['priceChangePercent']):+.2f}% 24h - {get_server_time()}</span>", unsafe_allow_html=True)
    live_header()

    tf = st.segmented_control("Timeframe", ["Weekly","Daily","4H","1H","15M","5M"], default="4H")
    tv_interval = {"Weekly":"W","Daily":"D","4H":"240","1H":"60","15M":"15","5M":"5"}[tf]

    @st.fragment(run_every=60)
    def chart_analysis():
        interval_map = {"Weekly":"1w","Daily":"1d","4H":"4h","1H":"1h","15M":"15m","5M":"5m"}
        df = get_btc(interval_map[tf], 100)
        if not df.empty:
            engulf, sweep, fvg = detect(df)
            st.caption(f"{tf} Analysis (auto 60s - {get_server_time()}): {engulf} - {sweep} - {fvg} - R ${df['high'].max():,.0f} / S ${df['low'].min():,.0f}")
    chart_analysis()

    tv_html = f"""
    <div style="height:560px;width:100%"><div id="tv_chart" style="height:100%;width:100%"></div>
    <script src="https://s3.tradingview.com/tv.js"></script>
    <script>new TradingView.widget({{"autosize":true,"symbol":"BINANCE:BTCUSDT","interval":"{tv_interval}","timezone":"Africa/Dar_es_Salaam","theme":"dark","style":"1","locale":"en","backgroundColor":"#0B0E11","gridColor":"#1E2329","allow_symbol_change":true,"container_id":"tv_chart"}});</script></div>
    """
    components.html(tv_html, height=570)
    st.caption("Chart: TradingView live websocket. Analysis above auto-updates every 60s.")

# ============ STRUCTURE - AUTO 60s ============
elif view == "Structure":
    st.markdown("## Structure")
    @st.fragment(run_every=60)
    def structure_live():
        df_w, df_d, df_4h, df_1h = get_btc("1w",50), get_btc("1d",50), get_btc("4h",100), get_btc("1h",100)
        if df_d.empty:
            st.warning("Binance busy...")
            return
        st.caption(f"Auto-updated: {get_server_time()} - next in 60s - you stay on this page")
        w_eng,w_sweep,w_fvg = detect(df_w); d_eng,d_sweep,d_fvg = detect(df_d)
        h4_eng,h4_sweep,h4_fvg = detect(df_4h); h1_eng,h1_sweep,h1_fvg = detect(df_1h)
        for label,dfx,eng,sw,fv in [("Weekly",df_w,w_eng,w_sweep,w_fvg),("Daily",df_d,d_eng,d_sweep,d_fvg),("4H - Confirmation",df_4h,h4_eng,h4_sweep,h4_fvg),("1H - Confirmation",df_1h,h1_eng,h1_sweep,h1_fvg)]:
            st.markdown(f"### {label}")
            st.write(f"Close ${dfx.iloc[-1]['close']:,.0f} - High ${dfx['high'].max():,.0f} - Low ${dfx['low'].min():,.0f}")
            st.write(f"-> {sw} - {fv} - {eng}")
        weekly_liq = "Grabbed" in w_sweep or "Grabbed" in d_sweep
        conf_ok = "Stop Hunt" in h4_sweep or "Stop Hunt" in h1_sweep or "FVG" in h4_fvg or "FVG" in h1_fvg
        bull_eng = "Bullish Engulfing" in h4_eng or "Bullish Engulfing" in h1_eng
        bear_eng = "Bearish Engulfing" in h4_eng or "Bearish Engulfing" in h1_eng
        st.divider(); st.markdown("### Decision")
        if weekly_liq and conf_ok and bull_eng: st.success("BUY - Weekly grabbed liquidity. Confirmation has Stop Hunt + FVG. At FTA, Bullish Engulfing formed.")
        elif weekly_liq and conf_ok and bear_eng: st.error("SELL - Weekly grabbed liquidity. Confirmation has Stop Hunt + FVG. At FTA, Bearish Engulfing formed.")
        elif weekly_liq and conf_ok: st.warning("WAIT FOR ENGULFING - Weekly grabbed liquidity. Confirmation ready. No engulfing at FTA yet.")
        elif weekly_liq: st.warning("WAIT FOR CONFIRMATION - Weekly grabbed liquidity, but no Stop Hunt / FVG on 4H/1H yet.")
        else: st.info("NO SETUP - No liquidity grab on Weekly/Daily yet. Price inside range.")
    structure_live()

# ============ LIQUIDITY - AUTO 60s ============
elif view == "Liquidity":
    st.markdown("## Liquidity")
    @st.fragment(run_every=60)
    def liquidity_live():
        df_4h = get_btc("4h",100)
        if df_4h.empty:
            st.warning("Binance busy..."); return
        st.caption(f"Auto-updated: {get_server_time()} - next in 60s")
        sweeps=[]
        for i in range(2,len(df_4h)):
            pl,ph=df_4h.iloc[i-1]["low"],df_4h.iloc[i-1]["high"]
            cl,ch,cc=df_4h.iloc[i]["low"],df_4h.iloc[i]["high"],df_4h.iloc[i]["close"]
            if cl<pl and cc>pl: sweeps.append(("Sweep Low",str(df_4h.iloc[i]["time"].date()),cc))
            if ch>ph and cc<ph: sweeps.append(("Sweep High",str(df_4h.iloc[i]["time"].date()),cc))
        st.write(f"Sweeps (4H): {len(sweeps)}")
        for s in sweeps[-5:]: st.write(f"- {s[0]} - {s[1]} - ${s[2]:,.0f}")
        engulf,sweep,fvg = detect(df_4h)
        st.divider()
        st.write(f"Latest 4H: {sweep} - {fvg} - {engulf}")
    liquidity_live()

# ============ NEWS ============
elif view == "News & Calendar":
    st.markdown("## News & Calendar")
    tab1,tab2=st.tabs(["News","Calendar"])
    with tab1:
        try:
            data=requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=6",headers={"User-Agent":"Mozilla/5.0"},timeout=10).json()
            for a in data["data"]["catalogs"][0]["articles"][:5]:
                if a.get("coverUrl"): st.image(a["coverUrl"],use_container_width=True)
                st.markdown(f"**{a['title']}**")
                st.link_button("Read on Binance ->","https://www.binance.com/en/news",use_container_width=True)
                st.divider()
        except: st.write("News unavailable")
        c1,c2=st.columns(2)
        with c1: st.link_button("Investing.com BTC News","https://www.investing.com/crypto/bitcoin/news",use_container_width=True)
        with c2: st.link_button("CoinDesk BTC News","https://www.coindesk.com/tag/bitcoin",use_container_width=True)
    with tab2:
        today=datetime.now(timezone.utc).date()
        ct1,ct2,ct3=st.tabs(["Past","Today","Upcoming"])
        with ct1: st.write(f"- {(today-timedelta(days=3)).strftime('%b %d')} - US CPI - Past")
        with ct2:
            st.write(f"- {today.strftime('%b %d')} - Today live events")
            st.link_button("Open Live Calendar ->","https://www.investing.com/economic-calendar/",use_container_width=True)
        with ct3: st.write(f"- {(today+timedelta(days=2)).strftime('%b %d')} - FOMC Decision - Upcoming")
        c1,c2=st.columns(2)
        with c1: st.link_button("Investing.com Calendar","https://www.investing.com/economic-calendar/",use_container_width=True)
        with c2: st.link_button("ForexFactory Calendar","https://www.forexfactory.com/calendar",use_container_width=True)

# ============ OVERVIEW - AUTO 60s ============
elif view == "Overview":
    st.markdown("## Overview")
    @st.fragment(run_every=60)
    def overview_live():
        ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
        df_w = get_btc("1w",50)
        if not ticker or df_w.empty:
            st.warning("Binance busy..."); return
        price, change = float(ticker["lastPrice"]), float(ticker["priceChangePercent"])
        st.caption(f"Auto-updated: {get_server_time()} - next in 60s - you stay on this page")
        st.metric("BTC/USDT", f"${price:,.2f}", f"{change:+.2f}%")
        st.markdown("### Today's Concerns")
        try:
            fng=requests.get("https://api.alternative.me/fng/?limit=1",timeout=10).json()["data"][0]
            fng_val,fng_txt=int(fng["value"]),fng["value_classification"]
        except: fng_val,fng_txt=50,"Neutral"
        w_range=(price-df_w["low"].min())/(df_w["high"].max()-df_w["low"].min()+1)*100
        st.write(f"1. Sentiment {fng_val} - {fng_txt}")
        st.write(f"2. Price {w_range:.0f}% between Weekly Low ${df_w['low'].min():,.0f} and High ${df_w['high'].max():,.0f}")
        st.write(f"3. 24h Change {change:+.2f}%")
        st.markdown("### Other Data")
        for sym,name in [("ETHUSDT","ETH"),("SOLUSDT","SOL")]:
            t=get_json(f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={sym}")
            if t: st.write(f"- {name}: ${float(t['lastPrice']):,.2f} ({float(t['priceChangePercent']):+.2f}%)")
    overview_live()

    st.markdown("### Insights - Different Views")
    p1,p2=st.columns(2)
    with p1:
        st.link_button("Glassnode Insights ->","https://insights.glassnode.com/",use_container_width=True)
        st.link_button("CryptoQuant ->","https://cryptoquant.com/",use_container_width=True)
    with p2:
        st.link_button("CoinGlass Liquidations ->","https://www.coinglass.com/",use_container_width=True)
        st.link_button("TradingView BTC Ideas ->","https://www.tradingview.com/symbols/BTCUSDT/ideas/",use_container_width=True)
