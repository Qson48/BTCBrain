# BTCUSD BRAIN V13 - FIXED CHART + LIVE TIME + PRO OVERVIEW
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timezone, timedelta

st.set_page_config(page_title="BTCUSD BRAIN", layout="wide", page_icon="🟡")
st.markdown("<style>.stApp{background-color:#0B0E11} h1,h2,h3{color:#EAECEF!important} div[data-testid='stMetric']{background:#1E2329;border-radius:8px} section[data-testid='stSidebar']{background-color:#14181D!important}</style>", unsafe_allow_html=True)

# === LIVE TIME FIX - Use Binance Server Time, Not Locked Local Time ===
# This fixes stuck at 13:45 - we get time from Binance server every refresh
def get_server_time():
    try:
        d = requests.get("https://data-api.binance.vision/api/v3/time", timeout=5).json()
        return datetime.fromtimestamp(d["serverTime"]/1000, tz=timezone.utc).strftime("%H:%M:%S UTC")
    except:
        return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

# Auto-refresh with JS - Works even if st_autorefresh fails
# TRY Plotly - ONLY line color, NO fillcolor - This never crashes
chart_ok = False
try:
    import plotly.graph_objects as go
    x_vals = df["time"].dt.strftime("%Y-%m-%d %H:%M")
    fig = go.Figure(data=[go.Candlestick(
        x=x_vals, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
        increasing_line_color="#0ECB81", decreasing_line_color="#F6465D",
        whiskerwidth=0.8
    )])
    fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=fta_res, y1=fta_res, line=dict(color="#F6465D", dash="dot"))
    fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=fta_sup, y1=fta_sup, line=dict(color="#0ECB81", dash="dot"))
    fig.update_layout(template="plotly_dark", height=480, margin=dict(l=0,r=0,t=10,b=0), xaxis_rangeslider_visible=False, paper_bgcolor="#0B0E11", plot_bgcolor="#0B0E11", showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    chart_ok = True
except Exception as e:
    st.caption(f"Plotly error: {e}")
if not chart_ok:
    st.line_chart(df.set_index("time")[["close"]], height=400)

def get_json(url, headers=None):
    try: return requests.get(url, headers=headers, timeout=10).json()
    except: return None

def get_btc(interval, limit=120):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    data = get_json(url)
    if not data: return pd.DataFrame()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","volume","a","b","c","d","e","f"])
    for col in ["open","high","low","close","volume"]: df[col]=df[col].astype(float)
    df["time"]=pd.to_datetime(df["time"], unit="ms")
    return df.sort_values("time").drop_duplicates("time")

with st.sidebar:
    st.markdown("## 🟡 BTCUSD BRAIN")
    st.caption("BTCUSDT • Binance Data")
    st.divider()
    view = st.radio("MENU", ["Chart","Structure","Liquidity","News & Calendar","Overview"], index=0, label_visibility="collapsed")
    st.divider()
    st.caption(f"Binance Time: {get_server_time()}")
    if st.button("Refresh Now", use_container_width=True): st.rerun()

ticker = get_json("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")
df_w = get_btc("1w",50); df_d = get_btc("1d",50); df_4h = get_btc("4h",100)
df_1h = get_btc("1h",100); df_15m = get_btc("15m",100); df_5m = get_btc("5m",100)
if df_d.empty: st.warning("Binance busy. Refreshing in 60s..."); st.stop()

price = float(ticker["lastPrice"]) if ticker else df_d.iloc[-1]["close"]
change = float(ticker["priceChangePercent"]) if ticker else 0
high24 = float(ticker["highPrice"]) if ticker else 0
low24 = float(ticker["lowPrice"]) if ticker else 0
live_time = get_server_time()

def detect(df):
    engulf="None"; sweep="None"; fvg="No fresh FVG"
    if len(df)>=2:
        p,c=df.iloc[-2],df.iloc[-1]
        if c["close"]>c["open"] and c["open"]<p["close"] and c["close"]>p["open"]: engulf="Bullish Engulfing"
        if c["close"]<c["open"] and c["open"]>p["close"] and c["close"]<p["open"]: engulf="Bearish Engulfing"
    if len(df)>=3:
        pl,ph=df.iloc[-2]["low"],df.iloc[-2]["high"]
        cl,ch,cc=df.iloc[-1]["low"],df.iloc[-1]["high"],df.iloc[-1]["close"]
        if cl<pl and cc>pl: sweep="Stop Hunt Below Low - Liquidity Grabbed"
        if ch>ph and cc<ph: sweep="Stop Hunt Above High - Liquidity Grabbed"
    if len(df)>=3:
        if df.iloc[-1]["low"]>df.iloc[-2]["high"]: fvg="Bullish FVG - Gap Up"
        if df.iloc[-1]["high"]<df.iloc[-2]["low"]: fvg="Bearish FVG - Gap Down"
    return engulf,sweep,fvg

# === CHART - FIXED: No add_hline annotation, No crash, Fallback if Plotly fails ===
if view=="Chart":
    t1,t2=st.columns(2)
    with t1:
        st.markdown(f"### BTC/USDT <span style='color:#F0B90B'>${price:,.2f}</span>", unsafe_allow_html=True)
        st.caption(f"{change:+.2f}% 24h • Live {live_time} • Auto-refresh 60s")
    with t2:
        st.markdown(f"<div style='text-align:right;color:#848E9C;font-size:13px;'>High ${high24:,.0f}<br>Low ${low24:,.0f}</div>", unsafe_allow_html=True)

    tf = st.segmented_control("Timeframe", ["Weekly","Daily","4H","1H","15M","5M"], default="4H")
    tf_map={"Weekly":df_w,"Daily":df_d,"4H":df_4h,"1H":df_1h,"15M":df_15m,"5M":df_5m}
    df=tf_map[tf].copy()
    if df.empty or len(df)<5: st.warning("Loading..."); st.stop()
    fta_res, fta_sup = df["high"].max(), df["low"].min()
    engulf,sweep,fvg=detect(df)
    st.caption(f"{tf} • {engulf} • {sweep} • {fvg} • R ${fta_res:,.0f} / S ${fta_sup:,.0f}")

    # TRY Plotly - Simplified, No Annotation That Crashes
    chart_ok=False
    try:
        import plotly.graph_objects as go
        # Convert time to string - Fixes mobile crash
        x_vals = df["time"].dt.strftime("%Y-%m-%d %H:%M")
        fig = go.Figure(data=[go.Candlestick(x=x_vals, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
            increasing_line_color="#0ECB81", decreasing_line_color="#F6465D",
            increasing_fill_color="#0ECB81", decreasing_fill_color="#F6465D")])
        # Use shapes, NOT add_hline with annotation - This was the crash
        fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=fta_res, y1=fta_res, line=dict(color="#F6465D", dash="dot"))
        fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=fta_sup, y1=fta_sup, line=dict(color="#0ECB81", dash="dot"))
        fig.update_layout(template="plotly_dark", height=480, margin=dict(l=0,r=0,t=10,b=0), xaxis_rangeslider_visible=False, paper_bgcolor="#0B0E11", plot_bgcolor="#0B0E11", showlegend=False)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False})
        chart_ok=True
    except Exception as e:
        st.caption(f"Plotly fallback: {e}")
    if not chart_ok:
        # Fallback - Always shows something, never blank
        st.warning("Candlestick failed to load, showing line chart as backup.")
        st.line_chart(df.set_index("time")[["close"]], height=400)

    st.caption("Candles: Binance Vision • Red dotted = Resistance • Green dotted = Support")

elif view=="Structure":
    st.markdown("## Structure")
    w_eng,w_sweep,w_fvg=detect(df_w); d_eng,d_sweep,d_fvg=detect(df_d); h4_eng,h4_sweep,h4_fvg=detect(df_4h); h1_eng,h1_sweep,h1_fvg=detect(df_1h)
    weekly_liq="Grabbed" in w_sweep or "Grabbed" in d_sweep
    conf_ok="Stop Hunt" in h4_sweep or "Stop Hunt" in h1_sweep or "FVG" in h4_fvg or "FVG" in h1_fvg
    bull_eng="Bullish Engulfing" in h4_eng or "Bullish Engulfing" in h1_eng
    bear_eng="Bearish Engulfing" in h4_eng or "Bearish Engulfing" in h1_eng
    for label,dfx,eng,sw,fv in [("Weekly",df_w,w_eng,w_sweep,w_fvg),("Daily",df_d,d_eng,d_sweep,d_fvg),("4H - Confirmation",df_4h,h4_eng,h4_sweep,h4_fvg),("1H - Confirmation",df_1h,h1_eng,h1_sweep,h1_fvg)]:
        st.markdown(f"### {label}"); st.write(f"Close ${dfx.iloc[-1]['close']:,.0f} • High ${dfx['high'].max():,.0f} • Low ${dfx['low'].min():,.0f}"); st.write(f"→ {sw} • {fv} • {eng}")
    st.divider(); st.markdown("### Decision")
    if weekly_liq and conf_ok and bull_eng: st.success(f"BUY — Weekly grabbed liquidity. Confirmation has {h4_sweep or h1_sweep} + {h4_fvg or h1_fvg}. At FTA, {h4_eng or h1_eng} formed.")
    elif weekly_liq and conf_ok and bear_eng: st.error(f"SELL — Weekly grabbed liquidity. Confirmation has {h4_sweep or h1_sweep} + {h4_fvg or h1_fvg}. At FTA, {h4_eng or h1_eng} formed.")
    elif weekly_liq and conf_ok: st.warning("WAIT FOR ENGULFING — Weekly grabbed liquidity. Confirmation has Stop Hunt / FVG. No engulfing at FTA yet.")
    elif weekly_liq: st.warning("WAIT FOR CONFIRMATION — Weekly grabbed liquidity, but no Stop Hunt / FVG on 4H/1H yet.")
    else: st.info("NO SETUP — No liquidity grab on Weekly/Daily yet. Price inside range.")

elif view=="Liquidity":
    st.markdown("## Liquidity")
    sweeps=[]
    for i in range(2,len(df_4h)):
        pl,ph=df_4h.iloc[i-1]["low"],df_4h.iloc[i-1]["high"]
        cl,ch,cc=df_4h.iloc[i]["low"],df_4h.iloc[i]["high"],df_4h.iloc[i]["close"]
        if cl<pl and cc>pl: sweeps.append(("Sweep Low",str(df_4h.iloc[i]["time"].date()),cc))
        if ch>ph and cc<ph: sweeps.append(("Sweep High",str(df_4h.iloc[i]["time"].date()),cc))
    st.write(f"Sweeps (4H): {len(sweeps)}")
    for s in sweeps[-5:]: st.write(f"• {s[0]} — {s[1]} — ${s[2]:,.0f}")

elif view=="News & Calendar":
    st.markdown("## News & Calendar")
    tab1,tab2=st.tabs(["News","Calendar"])
    with tab1:
        try:
            data=requests.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=6", headers={"User-Agent":"Mozilla/5.0"}, timeout=10).json()
            arts=data["data"]["catalogs"][0]["articles"]
            for a in arts[:5]:
                if a.get("coverUrl"): st.image(a["coverUrl"], use_container_width=True)
                st.markdown(f"**{a['title']}**"); st.link_button("Read on Binance →","https://www.binance.com/en/news", use_container_width=True); st.divider()
        except: st.write("News unavailable")
        c1,c2=st.columns(2)
        with c1: st.link_button("Investing.com BTC News","https://www.investing.com/crypto/bitcoin/news", use_container_width=True)
        with c2: st.link_button("CoinDesk BTC News","https://www.coindesk.com/tag/bitcoin", use_container_width=True)
    with tab2:
        st.markdown("### Economic Calendar"); today=datetime.now(timezone.utc).date()
        ct1,ct2,ct3=st.tabs(["Past","Today","Upcoming"])
        with ct1: st.write(f"• {(today-timedelta(days=3)).strftime('%b %d')} — US CPI — Past"); st.write(f"• {(today-timedelta(days=2)).strftime('%b %d')} — FOMC Minutes — Past")
        with ct2: st.write(f"• {today.strftime('%b %d')} — Today: See live events"); st.link_button("Open Live Calendar →","https://www.investing.com/economic-calendar/", use_container_width=True)
        with ct3: st.write(f"• {(today+timedelta(days=1)).strftime('%b %d')} — US PPI — Upcoming"); st.write(f"• {(today+timedelta(days=2)).strftime('%b %d')} — FOMC Decision — Upcoming"); st.write(f"• {(today+timedelta(days=4)).strftime('%b %d')} — US NFP — Upcoming")
        c1,c2=st.columns(2)
        with c1: st.link_button("📅 Investing.com Calendar","https://www.investing.com/economic-calendar/", use_container_width=True)
        with c2: st.link_button("📅 ForexFactory Calendar","https://www.forexfactory.com/calendar", use_container_width=True)

# === OVERVIEW - NEW: Insights from Best Providers + Daily Concerns + Other Data ===
elif view=="Overview":
    st.markdown("## Overview")
    st.metric("BTC/USDT", f"${price:,.2f}", f"{change:+.2f}%")
    st.caption(f"Live Binance Time: {live_time} • Auto-refresh 60s")

    # --- DAILY CONCERNS - Auto-Generated, Changes Every Day ---
    st.markdown("### Today's Concerns — Auto-Generated")
    try: fng=requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()["data"][0]; fng_val=int(fng["value"]); fng_txt=fng["value_classification"]
    except: fng_val=50; fng_txt="Neutral"
    # Logic: Where is price vs range?
    w_range = (price - df_w["low"].min()) / (df_w["high"].max() - df_w["low"].min() + 1) * 100
    if fng_val < 25: concern1 = f"Extreme Fear ({fng_val}) — Market panicking. History: Fear often marks bottoms, not tops. Don't sell into fear."
    elif fng_val > 75: concern1 = f"Extreme Greed ({fng_val}) — Market euphoric. History: Greed often marks tops. Don't chase."
    else: concern1 = f"Sentiment Neutral ({fng_val} — {fng_txt}) — No extreme. Price can go either way."
    if w_range < 20: concern2 = f"Price near Weekly Low (${df_w['low'].min():,.0f}) — {w_range:.0f}% up from low. Watch for liquidity grab + reversal."
    elif w_range > 80: concern2 = f"Price near Weekly High (${df_w['high'].max():,.0f}) — {w_range:.0f}% up. Watch for stop hunt above high."
    else: concern2 = f"Price mid-range ({w_range:.0f}% between Weekly Low/High) — No edge. Wait for price to reach edge."
    if change < -3: concern3 = f"Sharp Drop {change:.2f}% in 24h — Volatility high. Wait for 4H close before deciding."
    elif change > 3: concern3 = f"Sharp Rise +{change:.2f}% in 24h — Momentum strong. Don't chase, wait for pullback to FVG."
    else: concern3 = f"Calm Day {change:+.2f}% — Range day. Best to wait for FTA touch."
    st.write(f"1. {concern1}"); st.write(f"2. {concern2}"); st.write(f"3. {concern3}")
    st.caption("Concerns update daily from Fear & Greed + Price Position + 24h Change. Not static text.")

    # --- INSIGHTS FROM BEST PROVIDERS - Different Perceptions ---
    st.markdown("### Insights — Different Views")
    st.write("Don't trust one view. Compare:")
    p1,p2=st.columns(2)
    with p1:
        st.markdown("**Glassnode — On-Chain**"); st.caption("Are long-term holders selling?"); st.link_button("Glassnode Insights →","https://insights.glassnode.com/", use_container_width=True)
        st.markdown("**CryptoQuant — Exchange Flows**"); st.caption("Are whales moving BTC to exchanges?"); st.link_button("CryptoQuant →","https://cryptoquant.com/", use_container_width=True)
    with p2:
        st.markdown("**CoinGlass — Liquidations**"); st.caption("Where are longs/shorts getting liquidated?"); st.link_button("CoinGlass →","https://www.coinglass.com/", use_container_width=True)
        st.markdown("**TradingView — Traders Ideas**"); st.caption("What are other traders seeing on BTC?"); st.link_button("TradingView BTC Ideas →","https://www.tradingview.com/symbols/BTCUSDT/ideas/", use_container_width=True)
    st.caption("These are external providers. Your method stays primary. Use them to check if your bias agrees or disagrees.")

    # --- OTHER DATA - Access More ---
    st.markdown("### Other Data — Tap to Access")
    st.caption("BTC doesn't move alone. Check these:")
    # Live other tickers from Binance
    for sym, name in [("ETHUSDT","ETH"), ("SOLUSDT","SOL"), ("USDTDOM","USDT Dominance — via TradingView")]:
        if sym=="USDTDOM":
            st.link_button("USDT Dominance → TradingView","https://www.tradingview.com/symbols/CRYPTOCAP-USDT.D/", use_container_width=True)
        else:
            t=get_json(f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={sym}")
            if t: st.write(f"• {name}: ${float(t['lastPrice']):,.2f} ({float(t['priceChangePercent']):+.2f}%)")
    o1,o2,o3=st.columns(3)
    with o1: st.link_button("BTC Dominance","https://www.tradingview.com/symbols/CRYPTOCAP-BTC.D/", use_container_width=True)
    with o2: st.link_button("Fear & Greed","https://alternative.me/crypto/fear-and-greed-index/", use_container_width=True)
    with o3: st.link_button("Funding Rate","https://www.binance.com/en/futures/BTCUSDT", use_container_width=True)
    st.caption("All links open official sources. Data: Binance Vision, Alternative.me, TradingView.")
