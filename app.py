import streamlit as st
import yfinance as yf
import pandas as pd
import polars as pl
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime

# Page Configuration
st.set_page_config(
    page_title="Multi-Timeframe Momentum Pullback Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Clean Theme
st.markdown("""
<style>
    .stApp {
        background-color: #f8fafc;
        color: #0f172a;
    }
    .metric-card {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 16px;
        border-left: 4px solid #2563eb;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1);
        margin-bottom: 10px;
        border-top: 1px solid #e2e8f0;
        border-right: 1px solid #e2e8f0;
        border-bottom: 1px solid #e2e8f0;
    }
    .metric-title {
        color: #64748b;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-value {
        color: #0f172a;
        font-size: 22px;
        font-weight: 800;
        margin-top: 4px;
    }
    .status-bullish {
        color: #16a34a;
        font-weight: bold;
    }
    .status-bearish {
        color: #dc2626;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

st.title("📈 Multi-Timeframe Momentum Pullback Dashboard")
st.caption("Quantitative screening engine for Weekly EMA trend setups, green volume expansion, and Daily EMA reclaim entries with dynamic ADR risk controls.")

# Helper to classify market cap tier and recommended volume multiplier & R-multiple
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_market_cap_info(symbol: str):
    mcap = 0
    try:
        t = yf.Ticker(symbol)
        info = t.info if hasattr(t, 'info') and isinstance(t.info, dict) else {}
        mcap = info.get('marketCap', 0) if info else 0
    except Exception:
        mcap = 0

    if not mcap:
        # Fallback dictionary for common major symbols if yf info fails
        known_mcaps = {
            "NVDA": 3_100_000_000_000,
            "AAPL": 3_400_000_000_000,
            "MSFT": 3_300_000_000_000,
            "AMZN": 2_100_000_000_000,
            "GOOGL": 2_200_000_000_000,
            "META": 1_300_000_000_000,
            "TSLA": 750_000_000_000,
            "AMD": 240_000_000_000,
            "SPY": 550_000_000_000,
            "QQQ": 290_000_000_000,
        }
        mcap = known_mcaps.get(symbol.upper(), 0)

    if mcap >= 200_000_000_000:
        tier_label = "Mega Cap (≥ $200B)"
        rec_vol_mult = 1.2
        rec_r_mult = 2.0
    elif mcap >= 10_000_000_000:
        tier_label = "Large Cap ($10B to $200B)"
        rec_vol_mult = 1.5
        rec_r_mult = 2.0
    elif mcap >= 2_000_000_000:
        tier_label = "Mid Cap ($2B to $10B)"
        rec_vol_mult = 1.8
        rec_r_mult = 2.5
    else:
        tier_label = "Small/Micro Cap (< $2B)" if mcap > 0 else "Unclassified (< $2B)"
        rec_vol_mult = 2.5
        rec_r_mult = 3.0

    return mcap, tier_label, rec_vol_mult, rec_r_mult

# --- SESSION STATE INITIALIZATION & TICKER GATING ---
if "last_ticker" not in st.session_state:
    st.session_state["last_ticker"] = ""

# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Parameters & Risk Controls")

ticker_input = st.sidebar.text_input(
    "Ticker Symbol",
    value="NVDA" if not st.session_state["last_ticker"] else st.session_state["last_ticker"],
    help="Enter stock ticker symbol (e.g., NVDA, AAPL, TSLA, AMD)"
).strip().upper()

if not ticker_input:
    ticker_input = "NVDA"

# ONLY recalculate and overwrite session state when ticker_input != last_ticker
if ticker_input != st.session_state["last_ticker"]:
    mcap, tier_label, rec_vol_mult, rec_r_mult = fetch_market_cap_info(ticker_input)
    st.session_state["vol_mult"] = rec_vol_mult
    st.session_state["r_mult"] = rec_r_mult
    st.session_state["market_cap_val"] = mcap
    st.session_state["tier_label_val"] = tier_label
    st.session_state["last_ticker"] = ticker_input

# Format helper for Market Cap
def format_market_cap(val: float) -> str:
    if val >= 1e12:
        return f"${val / 1e12:.2f}T"
    elif val >= 1e9:
        return f"${val / 1e9:.2f}B"
    elif val >= 1e6:
        return f"${val / 1e6:.2f}M"
    elif val > 0:
        return f"${val:,.0f}"
    else:
        return "N/A"

mcap_display = st.session_state.get("market_cap_val", 0)
tier_display = st.session_state.get("tier_label_val", "Unclassified")

st.sidebar.markdown(f"""
<div style="background-color: #ffffff; padding: 12px; border-radius: 8px; border: 1px solid #cbd5e1; margin-top: -5px; margin-bottom: 12px; box-shadow: 0 1px 2px 0 rgba(0,0,0,0.05);">
    <div style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px;">🏢 Market Cap Metadata</div>
    <div style="font-size: 16px; font-weight: 800; color: #0f172a; margin-top: 2px;">{format_market_cap(mcap_display)}</div>
    <div style="font-size: 12px; font-weight: 700; color: #2563eb; margin-top: 2px;">Tier: {tier_display}</div>
    <div style="font-size: 11px; color: #475569; margin-top: 4px; border-top: 1px solid #f1f5f9; padding-top: 4px;">
        Defaults: <b>Vol {st.session_state.get('vol_mult', 2.0):.1f}x</b> | <b>R-Mult {st.session_state.get('r_mult', 2.0):.1f}x</b>
    </div>
</div>
""", unsafe_allow_html=True)

years_lookback = st.sidebar.slider(
    "Historical Lookback (Years)",
    min_value=2,
    max_value=10,
    value=2,
    step=1,
    help="Select historical backtest timeframe window in years."
)

vol_multiplier = st.sidebar.slider(
    "Volume Spike Threshold (vs 20-Wk Avg)",
    min_value=1.0,
    max_value=5.0,
    step=0.1,
    key="vol_mult",
    help="Multiplier relative to 20-week volume moving average on green weeks (Close > Open) to confirm institutional volume expansion."
)

adr_option = st.sidebar.selectbox(
    "Stop Loss Basis (ADR)",
    options=["8-day ADR", "15-day ADR", "21-day ADR"],
    index=1,
    help="Calculates average daily percentage volatility range over specified recent trading days."
)

adr_period_map = {"8-day ADR": 8, "15-day ADR": 15, "21-day ADR": 21}
selected_adr_days = adr_period_map[adr_option]

r_multiple = st.sidebar.selectbox(
    "Take Profit Multiplier (R-Multiple)",
    options=[1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0],
    key="r_mult",
    help="Sets profit target as a multiple of initial stop loss risk distance."
)

# --- DATA FETCHING & HIGH-PERFORMANCE MULTI-TIMEFRAME PROCESSING ENGINE ---
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_and_process_data(symbol: str, vol_thresh: float, adr_days: int, r_mult: float, years: int = 2):
    try:
        t = yf.Ticker(symbol)
        
        # 1. Fetch Weekly Data
        weekly_df = t.history(period=f"{years}y", interval="1wk")
        if weekly_df.empty or len(weekly_df) < 25:
            return None, f"Insufficient or invalid weekly historical data returned for '{symbol}'."

        # 2. Fetch Daily Data
        daily_df = t.history(period=f"{years}y", interval="1d")
        if daily_df.empty or len(daily_df) < 50:
            return None, f"Could not fetch daily price history for '{symbol}'."

        # --- WEEKLY INDICATORS PROCESSING WITH POLARS ---
        w_reset = weekly_df.reset_index()
        w_reset.columns = [str(col).capitalize() for col in w_reset.columns]
        if 'Date' not in w_reset.columns:
            w_reset.rename(columns={w_reset.columns[0]: 'Date'}, inplace=True)

        pl_w = pl.from_pandas(w_reset, include_index=False)
        pl_w = pl_w.with_columns([
            pl.col("Close").ewm_mean(span=8, adjust=False).alias("W_EMA_8"),
            pl.col("Close").ewm_mean(span=21, adjust=False).alias("W_EMA_21"),
            pl.col("Volume").rolling_mean(window_size=20).alias("W_Vol_SMA_20")
        ])
        pl_w = pl_w.with_columns([
            (pl.col("W_EMA_8") - pl.col("W_EMA_8").shift(1)).alias("W_EMA_8_Slope"),
            (pl.col("W_EMA_21") - pl.col("W_EMA_21").shift(1)).alias("W_EMA_21_Slope")
        ])
        p_w = pl_w.to_pandas()

        # --- DAILY INDICATORS & ADR PROCESSING WITH POLARS ---
        d_reset = daily_df.reset_index()
        d_reset.columns = [str(col).capitalize() for col in d_reset.columns]
        if 'Date' not in d_reset.columns:
            d_reset.rename(columns={d_reset.columns[0]: 'Date'}, inplace=True)

        pl_d = pl.from_pandas(d_reset, include_index=False)
        pl_d = pl_d.with_columns([
            pl.col("Volume").rolling_mean(window_size=20).alias("D_Vol_SMA_20")
        ])
        p_d = pl_d.to_pandas()

        # Normalize Date columns to datetime for merging
        p_w['Date'] = pd.to_datetime(p_w['Date']).dt.tz_localize(None)
        p_d['Date'] = pd.to_datetime(p_d['Date']).dt.tz_localize(None)

        # Calculate ADR % from specified recent trading days
        daily_adr_series = (p_d['High'] - p_d['Low']) / p_d['Close']
        recent_adr_series = daily_adr_series.tail(adr_days)
        adr_pct = float(recent_adr_series.mean()) if len(recent_adr_series) > 0 else 0.035

        # Calculate Weekly Indicators
        p_w['W_EMA_8_Up_3w'] = (
            (p_w['W_EMA_8'] > p_w['W_EMA_8'].shift(1)) &
            (p_w['W_EMA_8'].shift(1) > p_w['W_EMA_8'].shift(2)) &
            (p_w['W_EMA_8'].shift(2) > p_w['W_EMA_8'].shift(3))
        )

        # Merge Weekly EMAs onto Daily Rows step-wise via pd.merge_asof
        merged_d = pd.merge_asof(
            p_d.sort_values('Date'),
            p_w[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'W_EMA_8', 'W_EMA_21', 'W_EMA_8_Slope', 'W_EMA_21_Slope', 'W_EMA_8_Up_3w', 'W_Vol_SMA_20']].rename(columns={
                'Open': 'W_Open', 'High': 'W_High', 'Low': 'W_Low', 'Close': 'W_Close',
                'Volume': 'W_Volume'
            }).sort_values('Date'),
            on='Date',
            direction='backward'
        )

        # Identify Weekly Setup Flags
        # Weekly setup: 8 EMA > 21 EMA, Green Weekly Candle (Close > Open), Volume Spike >= Threshold * SMA20, Low touches/dips non-declining 8 or 21 EMA (Slope >= 0)
        p_w['W_Bullish'] = p_w['W_EMA_8'] > p_w['W_EMA_21']
        p_w['W_Green_Vol_Spike'] = (p_w['Close'] > p_w['Open']) & (p_w['Volume'] >= p_w['W_Vol_SMA_20'] * vol_thresh)
        p_w['W_Pullback_Touch'] = ((p_w['Low'] <= p_w['W_EMA_8']) & (p_w['W_EMA_8_Slope'] >= 0)) | \
                                  ((p_w['Low'] <= p_w['W_EMA_21']) & (p_w['W_EMA_21_Slope'] >= 0))

        vol_window = 4
        setup_weekly_dates = set()

        for i in range(21, len(p_w)):
            if p_w.at[i, 'W_Bullish'] and p_w.at[i, 'W_Pullback_Touch']:
                sub_w = p_w.iloc[max(0, i - vol_window + 1): i + 1]
                if sub_w['W_Green_Vol_Spike'].any():
                    setup_weekly_dates.add(p_w.at[i, 'Date'])

        # Filter active daily rows where weekly setup was active
        merged_d['W_Setup_Active'] = merged_d['Date'].apply(lambda dt: any(abs((dt - w_dt).days) <= 10 for w_dt in setup_weekly_dates))

        # --- MULTI-TIMEFRAME DAILY RECLAIM SIGNAL ENGINE ---
        signals = []
        in_trade_until_idx = -1

        for i in range(1, len(merged_d)):
            if i <= in_trade_until_idx:
                continue

            row = merged_d.iloc[i]
            prev_row = merged_d.iloc[i - 1]

            w_ema8 = row['W_EMA_8']
            w_ema21 = row['W_EMA_21']
            w_ema8_slope = row['W_EMA_8_Slope']
            w_ema21_slope = row['W_EMA_21_Slope']

            if pd.isna(w_ema8) or pd.isna(w_ema21):
                continue

            # Require active weekly trend setup
            bullish_trend = w_ema8 > w_ema21
            if not bullish_trend:
                continue

            # Check if daily low dipped below weekly EMA (8 or 21 EMA) recently (within last 3 trading days)
            recent_sub_d = merged_d.iloc[max(0, i - 3): i + 1]
            dipped_below_8 = (recent_sub_d['Low'] <= recent_sub_d['W_EMA_8']).any()
            dipped_below_21 = (recent_sub_d['Low'] <= recent_sub_d['W_EMA_21']).any()

            # Daily Reclaim Condition:
            # First day where Daily Close > Weekly EMA after dipping below AND target Weekly EMA Slope >= 0 (not sloping downward)
            reclaim_8 = (
                dipped_below_8 and 
                (row['Close'] > w_ema8) and 
                (prev_row['Close'] <= prev_row['W_EMA_8'] or prev_row['Low'] <= prev_row['W_EMA_8']) and
                (not pd.isna(w_ema8_slope) and w_ema8_slope >= 0)
            )
            reclaim_21 = (
                dipped_below_21 and 
                (row['Close'] > w_ema21) and 
                (prev_row['Close'] <= prev_row['W_EMA_21'] or prev_row['Low'] <= prev_row['W_EMA_21']) and
                (not pd.isna(w_ema21_slope) and w_ema21_slope >= 0)
            )

            # Verify recent green weekly volume expansion
            has_w_vol_spike = (row['W_Close'] > row['W_Open']) and (row['W_Volume'] >= row['W_Vol_SMA_20'] * vol_thresh) if not pd.isna(row['W_Vol_SMA_20']) else False

            # Evaluate Initial Base Entry vs Secondary Re-entry (Pyramiding with 3-Week EMA Trajectory Filter)
            is_base_entry = (reclaim_8 or reclaim_21) and (row['W_Setup_Active'] or has_w_vol_spike)
            w_ema8_up_3w = bool(row.get('W_EMA_8_Up_3w', False)) if not pd.isna(row.get('W_EMA_8_Up_3w', False)) else False
            is_reentry = reclaim_8 and w_ema8_up_3w and (not is_base_entry)

            if is_base_entry or is_reentry:
                entry_type = "Base Entry" if is_base_entry else "Secondary Re-entry"
                reclaim_level = ("Weekly 8 EMA" if reclaim_8 else "Weekly 21 EMA") if is_base_entry else "Weekly 8 EMA (Re-entry)"

                entry_price = float(row['Close'])
                stop_dist = entry_price * float(adr_pct)
                stop_loss = entry_price - stop_dist
                take_profit = entry_price + (stop_dist * r_mult)

                date_val = row['Date']
                date_str = date_val.strftime('%Y-%m-%d') if hasattr(date_val, 'strftime') else str(date_val)[:10]

                d_vol = row['Volume']
                d_vol_sma = row['D_Vol_SMA_20']
                vol_ratio = float(d_vol / d_vol_sma) if (not pd.isna(d_vol_sma) and d_vol_sma > 0) else 1.0

                # Forward exit evaluation on subsequent daily bars
                exit_info = None
                for k in range(i + 1, len(merged_d)):
                    k_row = merged_d.iloc[k]
                    k_low = float(k_row['Low'])
                    k_high = float(k_row['High'])
                    k_date = k_row['Date']
                    k_date_str = k_date.strftime('%Y-%m-%d') if hasattr(k_date, 'strftime') else str(k_date)[:10]

                    if pd.isna(k_low) or pd.isna(k_high):
                        continue

                    # Check Stop Loss Hit on Daily Low
                    if k_low <= stop_loss:
                        exit_info = {
                            "type": "STOP_LOSS",
                            "index": k,
                            "date": k_date_str,
                            "exit_price": round(stop_loss, 2),
                            "candle_low": round(k_low, 2),
                            "candle_high": round(k_high, 2)
                        }
                        in_trade_until_idx = k
                        break
                    # Check Take Profit Hit on Daily High
                    elif k_high >= take_profit:
                        exit_info = {
                            "type": "TAKE_PROFIT",
                            "index": k,
                            "date": k_date_str,
                            "exit_price": round(take_profit, 2),
                            "candle_low": round(k_low, 2),
                            "candle_high": round(k_high, 2)
                        }
                        in_trade_until_idx = k
                        break

                signals.append({
                    "index": i,
                    "date": date_str,
                    "entry_price": round(entry_price, 2),
                    "stop_loss": round(stop_loss, 2),
                    "take_profit": round(take_profit, 2),
                    "stop_distance": round(stop_dist, 2),
                    "adr_pct": round(adr_pct * 100, 2),
                    "vol_ratio": round(vol_ratio, 2),
                    "low": round(float(row['Low']), 2),
                    "ema8": round(float(w_ema8), 2),
                    "ema21": round(float(w_ema21), 2),
                    "reclaim_level": reclaim_level,
                    "entry_type": entry_type,
                    "exit": exit_info
                })

        return {
            "symbol": symbol,
            "df": merged_d,
            "adr_pct": adr_pct,
            "signals": signals
        }, None

    except Exception as e:
        return None, f"Error processing ticker '{symbol}': {str(e)}"

# Execute Data Fetching
with st.spinner(f"Fetching multi-timeframe market data for {ticker_input}..."):
    data, error_msg = fetch_and_process_data(ticker_input, vol_multiplier, selected_adr_days, r_multiple, years_lookback)

if error_msg:
    st.error(f"❌ {error_msg}")
    st.info("Tip: Please check the ticker symbol (e.g. NVDA, AAPL, TSLA, SPY, QQQ) and try again.")
    st.stop()

p_df = data["df"]
signals = data["signals"]
adr_pct_val = data["adr_pct"]

# Extract Latest State for Scorecard
latest_row = p_df.iloc[-1]
latest_close = round(float(latest_row["Close"]), 2)
latest_ema8 = round(float(latest_row["W_EMA_8"]), 2) if not pd.isna(latest_row["W_EMA_8"]) else 0.0
latest_ema21 = round(float(latest_row["W_EMA_21"]), 2) if not pd.isna(latest_row["W_EMA_21"]) else 0.0
is_bullish = latest_ema8 > latest_ema21

last_signal = signals[-1] if signals else None

# --- SUMMARY SCORECARD PANEL ---
st.subheader("📊 Multi-Timeframe Scorecard")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    trend_str = "BULLISH 🟢" if is_bullish else "BEARISH 🔴"
    trend_color = "status-bullish" if is_bullish else "status-bearish"
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Weekly Trend State</div>
        <div class="metric-value {trend_color}">{trend_str}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">W-EMA 8: ${latest_ema8} | W-EMA 21: ${latest_ema21}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    trigger_date = last_signal["date"] if last_signal else "None in 2Y"
    exit_status = ""
    if last_signal:
        if last_signal["exit"]:
            exit_type = last_signal["exit"]["type"]
            exit_status = f" | Exit: {exit_type} ({last_signal['exit']['date']})"
        else:
            exit_status = " | Status: ACTIVE OPEN"

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Most Recent Daily Reclaim</div>
        <div class="metric-value">{trigger_date}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Level: {last_signal['reclaim_level'] if last_signal else '-'}{exit_status}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    entry_val = f"${last_signal['entry_price']:.2f}" if last_signal else f"${latest_close:.2f}"
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Daily Reclaim Entry</div>
        <div class="metric-value" style="color: #2563eb;">{entry_val}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Daily Close Price</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    stop_val = f"${last_signal['stop_loss']:.2f}" if last_signal else f"${latest_close * (1 - adr_pct_val):.2f}"
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Stop Loss Price ({adr_option})</div>
        <div class="metric-value" style="color: #dc2626;">{stop_val}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">ADR Volatility: {adr_pct_val*100:.2f}%</div>
    </div>
    """, unsafe_allow_html=True)

with col5:
    target_val = f"${last_signal['take_profit']:.2f}" if last_signal else f"${latest_close * (1 + adr_pct_val * r_multiple):.2f}"
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Target Price ({r_multiple:.1f}R Target)</div>
        <div class="metric-value" style="color: #16a34a;">{target_val}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Risk/Reward: 1:{r_multiple:.1f}</div>
    </div>
    """, unsafe_allow_html=True)

# --- AGGREGATE PER-SHARE PERFORMANCE METRICS ---
completed_trades = [s for s in signals if s.get("exit") is not None]
num_completed = len(completed_trades)
trade_pnls = [s["exit"]["exit_price"] - s["entry_price"] for s in completed_trades]

total_net_pnl = sum(trade_pnls) if trade_pnls else 0.0
total_points_won = sum(p for p in trade_pnls if p > 0)
total_points_lost = sum(p for p in trade_pnls if p < 0)
avg_pnl_per_trade = (total_net_pnl / num_completed) if num_completed > 0 else 0.0

st.markdown("<div style='margin-top: 12px; margin-bottom: 6px; font-weight: 700; color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px;'>💰 Historical Trade Performance Aggregation (Per Share)</div>", unsafe_allow_html=True)

m_col1, m_col2, m_col3, m_col4 = st.columns(4)

net_color = "#16a34a" if total_net_pnl >= 0 else "#dc2626"
net_sign = "+" if total_net_pnl > 0 else ""

with m_col1:
    st.markdown(f"""
    <div class="metric-card" style="border-left-color: {net_color};">
        <div class="metric-title">Total Net Gain/Loss ($/Share)</div>
        <div class="metric-value" style="color: {net_color};">{net_sign}${total_net_pnl:.2f}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Executed Exits: {num_completed} trades</div>
    </div>
    """, unsafe_allow_html=True)

with m_col2:
    st.markdown(f"""
    <div class="metric-card" style="border-left-color: #16a34a;">
        <div class="metric-title">Total Points Won ($/Share)</div>
        <div class="metric-value" style="color: #16a34a;">+${total_points_won:.2f}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Sum of Profit Exits</div>
    </div>
    """, unsafe_allow_html=True)

with m_col3:
    st.markdown(f"""
    <div class="metric-card" style="border-left-color: #dc2626;">
        <div class="metric-title">Total Points Lost ($/Share)</div>
        <div class="metric-value" style="color: #dc2626;">${total_points_lost:.2f}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Sum of Stop Loss Exits</div>
    </div>
    """, unsafe_allow_html=True)

avg_color = "#16a34a" if avg_pnl_per_trade >= 0 else "#dc2626"
avg_sign = "+" if avg_pnl_per_trade > 0 else ""

with m_col4:
    st.markdown(f"""
    <div class="metric-card" style="border-left-color: {avg_color};">
        <div class="metric-title">Avg PnL / Share / Trade</div>
        <div class="metric-value" style="color: {avg_color};">{avg_sign}${avg_pnl_per_trade:.2f}</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Per-Trade Average ($/Share)</div>
    </div>
    """, unsafe_allow_html=True)

# --- INTERACTIVE PLOTLY CHART ---
st.subheader(f"🕯️ Interactive Daily Chart: {ticker_input} (Weekly EMA Overlays)")

fig = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.05,
    row_heights=[0.65, 0.35],
    subplot_titles=(f"{ticker_input} Daily Price, Weekly EMA Trend & Daily Reclaim Exits", "Daily Volume vs 20-Day Moving Average (35% Subplot Height)")
)

# 1. Candlestick Trace (Daily)
fig.add_trace(
    go.Candlestick(
        x=p_df['Date'],
        open=p_df['Open'],
        high=p_df['High'],
        low=p_df['Low'],
        close=p_df['Close'],
        name='Daily Price',
        increasing_line_color='#089981',
        decreasing_line_color='#f23645'
    ),
    row=1, col=1
)

# 2. Overlaid Weekly 8 EMA Line (Orange)
fig.add_trace(
    go.Scatter(
        x=p_df['Date'],
        y=p_df['W_EMA_8'],
        mode='lines',
        name='Weekly 8 EMA',
        line=dict(color='#ff9800', width=2)
    ),
    row=1, col=1
)

# 3. Overlaid Weekly 21 EMA Line (Blue)
fig.add_trace(
    go.Scatter(
        x=p_df['Date'],
        y=p_df['W_EMA_21'],
        mode='lines',
        name='Weekly 21 EMA',
        line=dict(color='#2563eb', width=2)
    ),
    row=1, col=1
)

# 4. Daily Reclaim Buy Signal Markers (Green Upward Triangles)
if signals:
    sig_dates = [s["date"] for s in signals]
    sig_lows = [s["low"] * 0.985 for s in signals]
    sig_texts = [f"DAILY BUY RECLAIM ({s.get('entry_type', 'Base Entry')}) @ ${s['entry_price']}<br>Level: {s['reclaim_level']}<br>Stop: ${s['stop_loss']}<br>Target: ${s['take_profit']}" for s in signals]

    fig.add_trace(
        go.Scatter(
            x=sig_dates,
            y=sig_lows,
            mode='markers',
            name='Daily Buy Reclaim Signal',
            marker=dict(
                symbol='triangle-up',
                size=14,
                color='#10b981',
                line=dict(color='#065f46', width=1.5)
            ),
            text=sig_texts,
            hoverinfo='text'
        ),
        row=1, col=1
    )

    # 5. Exit Signal Markers (Red Down Arrow for Stop Loss, Green Star for Take Profit)
    stop_exit_dates, stop_exit_prices, stop_exit_texts = [], [], []
    target_exit_dates, target_exit_prices, target_exit_texts = [], [], []

    for s in signals:
        if s["exit"]:
            ex = s["exit"]
            if ex["type"] == "STOP_LOSS":
                stop_exit_dates.append(ex["date"])
                stop_exit_prices.append(ex["candle_high"] * 1.015)
                stop_exit_texts.append(
                    f"🛑 STOP LOSS HIT on {ex['date']}<br>Daily Entry: ${s['entry_price']} ({s['date']})<br>Stop Loss: ${s['stop_loss']}<br>Low Reached: ${ex['candle_low']}"
                )
            elif ex["type"] == "TAKE_PROFIT":
                target_exit_dates.append(ex["date"])
                target_exit_prices.append(ex["candle_high"] * 1.02)
                target_exit_texts.append(
                    f"🎯 TAKE PROFIT HIT on {ex['date']}<br>Daily Entry: ${s['entry_price']} ({s['date']})<br>Target: ${s['take_profit']}<br>High Reached: ${ex['candle_high']}"
                )

    if stop_exit_dates:
        fig.add_trace(
            go.Scatter(
                x=stop_exit_dates,
                y=stop_exit_prices,
                mode='markers',
                name='Stop Loss Hit 🔴',
                marker=dict(
                    symbol='triangle-down',
                    size=15,
                    color='#ef4444',
                    line=dict(color='#991b1b', width=1.5)
                ),
                text=stop_exit_texts,
                hoverinfo='text'
            ),
            row=1, col=1
        )

    if target_exit_dates:
        fig.add_trace(
            go.Scatter(
                x=target_exit_dates,
                y=target_exit_prices,
                mode='markers',
                name='Take Profit Hit ⭐',
                marker=dict(
                    symbol='star',
                    size=16,
                    color='#059669',
                    line=dict(color='#064e3b', width=1.5)
                ),
                text=target_exit_texts,
                hoverinfo='text'
            ),
            row=1, col=1
        )

# 6. Risk Geometry Lines & Shading for Most Recent Active Setup
if last_signal:
    sig_idx = last_signal["index"]
    entry_p = last_signal["entry_price"]
    stop_p = last_signal["stop_loss"]
    target_p = last_signal["take_profit"]

    # Limit level lines to duration of signal until exit or present
    end_idx = last_signal["exit"]["index"] if last_signal["exit"] else len(p_df) - 1
    sub_dates = p_df['Date'].iloc[sig_idx:end_idx + 1]

    # Entry Line (Blue Dotted)
    fig.add_trace(
        go.Scatter(
            x=sub_dates,
            y=[entry_p] * len(sub_dates),
            mode='lines',
            name=f'Daily Entry (${entry_p})',
            line=dict(color='#2563eb', width=2, dash='dot')
        ),
        row=1, col=1
    )

    # Stop Loss Line (Red Dashed)
    fig.add_trace(
        go.Scatter(
            x=sub_dates,
            y=[stop_p] * len(sub_dates),
            mode='lines',
            name=f'Stop Loss (${stop_p})',
            line=dict(color='#dc2626', width=2, dash='dash')
        ),
        row=1, col=1
    )

    # Take Profit Line (Green Dashed)
    fig.add_trace(
        go.Scatter(
            x=sub_dates,
            y=[target_p] * len(sub_dates),
            mode='lines',
            name=f'Take Profit (${target_p})',
            line=dict(color='#16a34a', width=2, dash='dash')
        ),
        row=1, col=1
    )

    # Shaded Risk & Reward Zones
    if len(sub_dates) > 0:
        fig.add_shape(
            type="rect",
            x0=sub_dates.iloc[0], y0=stop_p,
            x1=sub_dates.iloc[-1], y1=entry_p,
            fillcolor="rgba(220, 38, 38, 0.08)",
            line=dict(width=0),
            row=1, col=1
        )
        fig.add_shape(
            type="rect",
            x0=sub_dates.iloc[0], y0=entry_p,
            x1=sub_dates.iloc[-1], y1=target_p,
            fillcolor="rgba(22, 163, 74, 0.08)",
            line=dict(width=0),
            row=1, col=1
        )

# 7. Volume Subplot (35% total height)
colors_vol = ['#089981' if c >= o else '#f23645' for c, o in zip(p_df['Close'], p_df['Open'])]

fig.add_trace(
    go.Bar(
        x=p_df['Date'],
        y=p_df['Volume'],
        name='Daily Volume',
        marker_color=colors_vol,
        opacity=0.85
    ),
    row=2, col=1
)

# 8. Volume 20-Day Moving Average Line
fig.add_trace(
    go.Scatter(
        x=p_df['Date'],
        y=p_df['D_Vol_SMA_20'],
        mode='lines',
        name='20-Day Vol Avg',
        line=dict(color='#475569', width=2)
    ),
    row=2, col=1
)

# Clean Light Theme (plotly_white)
fig.update_layout(
    height=750,
    template="plotly_white",
    paper_bgcolor="#ffffff",
    plot_bgcolor="#ffffff",
    margin=dict(l=40, r=40, t=50, b=40),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11, color="#1e293b")),
    xaxis_rangeslider_visible=False,
    hovermode="x unified",
    font=dict(color="#1e293b")
)

fig.update_xaxes(showgrid=True, gridcolor='#e2e8f0', zerolinecolor='#cbd5e1')
fig.update_yaxes(showgrid=True, gridcolor='#e2e8f0', zerolinecolor='#cbd5e1')

st.plotly_chart(fig, use_container_width=True)

# --- DETAILED SIGNAL LOG & EXITS TABLE ---
st.subheader(f"📋 Historical Daily Reclaim Buy & Exit Signals ({years_lookback}-Year Window)")

if signals:
    records = []
    for s in signals:
        ex = s["exit"]
        records.append({
            "Signal Date": s["date"],
            "Entry Type": s.get("entry_type", "Base Entry"),
            "Reclaim Level": s["reclaim_level"],
            "Entry Price ($)": f"${s['entry_price']:.2f}",
            "Stop Loss ($)": f"${s['stop_loss']:.2f}",
            "Target Price ($)": f"${s['take_profit']:.2f}",
            "Risk Dist ($)": f"${s['stop_distance']:.2f}",
            "ADR Vol (%)": f"{s['adr_pct']:.2f}%",
            "Exit Status": f"🔴 {ex['type']} ({ex['date']})" if ex and ex['type'] == 'STOP_LOSS' else (f"⭐ {ex['type']} ({ex['date']})" if ex else "🟢 ACTIVE OPEN"),
            "Exit Date": ex["date"] if ex else "-",
            "Exit Price ($)": f"${ex['exit_price']:.2f}" if ex else "-"
        })

    sig_df_display = pd.DataFrame(records)
    st.dataframe(sig_df_display, use_container_width=True, hide_index=True)
else:
    st.info(f"No daily reclaim buy signals met all weekly trend & volume criteria within the {years_lookback}-year window for the selected parameter thresholds.")
