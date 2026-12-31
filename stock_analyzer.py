import sys
import json
import urllib.request
import datetime

def calculate_ema(prices, span):
    ema = []
    k = 2.0 / (span + 1.0)
    for i, p in enumerate(prices):
        if p is None:
            ema.append(None)
            continue
        valid_ema = [x for x in ema if x is not None]
        if len(valid_ema) == 0:
            ema.append(p)
        else:
            prev = valid_ema[-1]
            ema.append(p * k + prev * (1.0 - k))
    return ema

def calculate_sma(values, window):
    sma = []
    for i in range(len(values)):
        if i < window - 1:
            sma.append(None)
        else:
            sub = [v for v in values[i - window + 1:i + 1] if v is not None]
            if len(sub) == window:
                sma.append(sum(sub) / float(window))
            else:
                sma.append(None)
    return sma

def classify_market_cap(symbol: str):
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
        default_mult = 1.2
        default_r_mult = 2.0
    elif mcap >= 10_000_000_000:
        tier_label = "Large Cap ($10B to $200B)"
        default_mult = 1.5
        default_r_mult = 2.0
    elif mcap >= 2_000_000_000:
        tier_label = "Mid Cap ($2B to $10B)"
        default_mult = 1.8
        default_r_mult = 2.5
    else:
        tier_label = "Small/Micro Cap (< $2B)" if mcap > 0 else "Unclassified (< $2B)"
        default_mult = 2.5
        default_r_mult = 3.0
    return mcap, tier_label, default_mult, default_r_mult

def analyze(ticker="NVDA", vol_threshold=2.0, adr_days=15, r_multiple=2.0, years=2):
    try:
        # 1. Fetch Weekly Data
        url_w = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={years}y&interval=1wk"
        req_w = urllib.request.Request(url_w, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        res_w = urllib.request.urlopen(req_w, timeout=10)
        raw_w = json.loads(res_w.read().decode('utf-8'))['chart']['result'][0]

        ts_w = raw_w['timestamp']
        q_w = raw_w['indicators']['quote'][0]
        w_opens = q_w['open']
        w_highs = q_w['high']
        w_lows = q_w['low']
        w_closes = q_w['close']
        w_vols = q_w['volume']

        w_dates = [datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime('%Y-%m-%d') for ts in ts_w]

        # Calculate Weekly Indicators
        w_ema8 = calculate_ema(w_closes, 8)
        w_ema21 = calculate_ema(w_closes, 21)
        w_vol_sma20 = calculate_sma(w_vols, 20)

        weekly_bars = []
        for i in range(len(ts_w)):
            if w_closes[i] is None:
                continue
            prev_ema8 = w_ema8[i - 1] if i > 0 else None
            prev_ema21 = w_ema21[i - 1] if i > 0 else None

            ema8_val = w_ema8[i]
            ema21_val = w_ema21[i]

            ema8_slope = (ema8_val - prev_ema8) if (ema8_val is not None and prev_ema8 is not None) else None
            ema21_slope = (ema21_val - prev_ema21) if (ema21_val is not None and prev_ema21 is not None) else None

            ema8_up_3w = False
            if i >= 3:
                e0, e1, e2, e3 = w_ema8[i], w_ema8[i-1], w_ema8[i-2], w_ema8[i-3]
                if e0 is not None and e1 is not None and e2 is not None and e3 is not None:
                    if e0 > e1 and e1 > e2 and e2 > e3:
                        ema8_up_3w = True

            weekly_bars.append({
                "ts": ts_w[i],
                "date": w_dates[i],
                "open": w_opens[i],
                "high": w_highs[i],
                "low": w_lows[i],
                "close": w_closes[i],
                "volume": w_vols[i],
                "ema8": ema8_val,
                "ema21": ema21_val,
                "ema8_slope": ema8_slope,
                "ema21_slope": ema21_slope,
                "ema8_up_3w": ema8_up_3w,
                "vol_sma20": w_vol_sma20[i]
            })

        # 2. Fetch Daily Data
        url_d = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={years}y&interval=1d"
        req_d = urllib.request.Request(url_d, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        res_d = urllib.request.urlopen(req_d, timeout=10)
        raw_d = json.loads(res_d.read().decode('utf-8'))['chart']['result'][0]

        ts_d = raw_d['timestamp']
        q_d = raw_d['indicators']['quote'][0]
        d_opens = q_d['open']
        d_highs = q_d['high']
        d_lows = q_d['low']
        d_closes = q_d['close']
        d_vols = q_d['volume']

        d_dates = [datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime('%Y-%m-%d') for ts in ts_d]
        d_vol_sma20 = calculate_sma(d_vols, 20)

        # Calculate ADR % from recent daily bars
        daily_adr_pcts = []
        for h, l, c in zip(d_highs, d_lows, d_closes):
            if h is not None and l is not None and c is not None and c > 0:
                daily_adr_pcts.append((h - l) / c)

        recent_adr_pcts = daily_adr_pcts[-adr_days:] if len(daily_adr_pcts) >= adr_days else daily_adr_pcts
        adr_pct = sum(recent_adr_pcts) / len(recent_adr_pcts) if recent_adr_pcts else 0.035

        # Build clean daily bars and map weekly EMAs
        daily_series = []
        w_idx = 0
        num_w = len(weekly_bars)

        for j in range(len(ts_d)):
            if d_closes[j] is None or d_opens[j] is None:
                continue

            d_ts = ts_d[j]
            while w_idx + 1 < num_w and weekly_bars[w_idx + 1]["ts"] <= d_ts:
                w_idx += 1

            curr_w = weekly_bars[w_idx] if num_w > 0 else None

            daily_series.append({
                "ts": d_ts,
                "date": d_dates[j],
                "open": round(d_opens[j], 2),
                "high": round(d_highs[j], 2),
                "low": round(d_lows[j], 2),
                "close": round(d_closes[j], 2),
                "volume": int(d_vols[j]) if d_vols[j] is not None else 0,
                "vol_sma20": round(d_vol_sma20[j], 0) if d_vol_sma20[j] is not None else None,
                "w_date": curr_w["date"] if curr_w else None,
                "w_open": curr_w["open"] if curr_w else None,
                "w_close": curr_w["close"] if curr_w else None,
                "w_low": curr_w["low"] if curr_w else None,
                "w_volume": curr_w["volume"] if curr_w else None,
                "w_ema8": round(curr_w["ema8"], 2) if curr_w and curr_w["ema8"] is not None else None,
                "w_ema21": round(curr_w["ema21"], 2) if curr_w and curr_w["ema21"] is not None else None,
                "w_ema8_slope": curr_w["ema8_slope"] if curr_w else None,
                "w_ema21_slope": curr_w["ema21_slope"] if curr_w else None,
                "w_ema8_up_3w": curr_w["ema8_up_3w"] if curr_w else False,
                "w_vol_sma20": round(curr_w["vol_sma20"], 0) if curr_w and curr_w["vol_sma20"] is not None else None,
            })

        # Identify Weekly Setup Dates
        vol_window = 4
        setup_weekly_dates = set()

        for idx in range(21, len(weekly_bars)):
            wb = weekly_bars[idx]
            w_ema8_val = wb["ema8"]
            w_ema21_val = wb["ema21"]
            w_ema8_slope = wb["ema8_slope"]
            w_ema21_slope = wb["ema21_slope"]
            w_vol_sma = wb["vol_sma20"]

            if w_ema8_val is None or w_ema21_val is None or w_vol_sma is None or w_vol_sma <= 0:
                continue

            bullish = w_ema8_val > w_ema21_val
            pullback_touch = (
                (wb["low"] <= w_ema8_val and w_ema8_slope is not None and w_ema8_slope >= 0) or
                (wb["low"] <= w_ema21_val and w_ema21_slope is not None and w_ema21_slope >= 0)
            )

            has_green_vol_spike = False
            for k in range(max(0, idx - vol_window + 1), idx + 1):
                prev_wb = weekly_bars[k]
                if (prev_wb["close"] > prev_wb["open"] and 
                    prev_wb["vol_sma20"] is not None and prev_wb["vol_sma20"] > 0 and 
                    prev_wb["volume"] >= prev_wb["vol_sma20"] * vol_threshold):
                    has_green_vol_spike = True
                    break

            if bullish and pullback_touch and has_green_vol_spike:
                setup_weekly_dates.add(wb["date"])

        # Daily Refined Entry Trigger Evaluation
        signals = []
        in_trade_until_idx = -1

        for i in range(1, len(daily_series)):
            if i <= in_trade_until_idx:
                continue

            d_bar = daily_series[i]
            prev_d_bar = daily_series[i - 1]

            w_date = d_bar["w_date"]
            w_ema8_val = d_bar["w_ema8"]
            w_ema21_val = d_bar["w_ema21"]
            w_ema8_slope = d_bar["w_ema8_slope"]
            w_ema21_slope = d_bar["w_ema21_slope"]

            if not w_date or w_ema8_val is None or w_ema21_val is None:
                continue

            if w_ema8_val <= w_ema21_val:
                continue

            # Daily Reclaim Condition with Slope Filter
            recent_d = daily_series[max(0, i - 3): i + 1]
            dipped_below_8 = any(x["low"] <= x["w_ema8"] for x in recent_d if x["w_ema8"] is not None)
            dipped_below_21 = any(x["low"] <= x["w_ema21"] for x in recent_d if x["w_ema21"] is not None)

            reclaim_8 = (
                dipped_below_8 and 
                (d_bar["close"] > w_ema8_val) and 
                (prev_d_bar["close"] <= w_ema8_val or prev_d_bar["low"] <= w_ema8_val) and
                (w_ema8_slope is not None and w_ema8_slope >= 0)
            )
            reclaim_21 = (
                dipped_below_21 and 
                (d_bar["close"] > w_ema21_val) and 
                (prev_d_bar["close"] <= w_ema21_val or prev_d_bar["low"] <= w_ema21_val) and
                (w_ema21_slope is not None and w_ema21_slope >= 0)
            )

            is_w_setup = w_date in setup_weekly_dates
            has_w_vol_spike = (d_bar["w_close"] is not None and d_bar["w_open"] is not None and 
                               d_bar["w_close"] > d_bar["w_open"] and 
                               d_bar["w_vol_sma20"] is not None and d_bar["w_vol_sma20"] > 0 and 
                               d_bar["w_volume"] >= d_bar["w_vol_sma20"] * vol_threshold)

            # Evaluate Initial Base Entry vs Secondary Re-entry (Pyramiding with 3-Week EMA Trajectory Filter)
            is_base_entry = (reclaim_8 or reclaim_21) and (is_w_setup or has_w_vol_spike)
            w_ema8_up_3w = bool(d_bar.get("w_ema8_up_3w", False))
            is_reentry = reclaim_8 and w_ema8_up_3w and (not is_base_entry)

            if is_base_entry or is_reentry:
                entry_type = "Base Entry" if is_base_entry else "Secondary Re-entry"
                reclaim_level = ("Weekly 8 EMA" if reclaim_8 else "Weekly 21 EMA") if is_base_entry else "Weekly 8 EMA (Re-entry)"

                entry_price = float(d_bar["close"])
                stop_dist = entry_price * float(adr_pct)
                stop_loss = entry_price - stop_dist
                take_profit = entry_price + (stop_dist * r_multiple)
                vol_ratio = round(d_bar["volume"] / d_bar["vol_sma20"], 2) if d_bar["vol_sma20"] and d_bar["vol_sma20"] > 0 else 1.0

                # Forward exit evaluation on subsequent daily bars
                exit_info = None
                for k in range(i + 1, len(daily_series)):
                    k_bar = daily_series[k]
                    if k_bar["low"] <= stop_loss:
                        exit_info = {
                            "type": "STOP_LOSS",
                            "index": k,
                            "date": k_bar["date"],
                            "exit_price": round(stop_loss, 2),
                            "candle_low": round(k_bar["low"], 2),
                            "candle_high": round(k_bar["high"], 2)
                        }
                        in_trade_until_idx = k
                        break
                    elif k_bar["high"] >= take_profit:
                        exit_info = {
                            "type": "TAKE_PROFIT",
                            "index": k,
                            "date": k_bar["date"],
                            "exit_price": round(take_profit, 2),
                            "candle_low": round(k_bar["low"], 2),
                            "candle_high": round(k_bar["high"], 2)
                        }
                        in_trade_until_idx = k
                        break

                signals.append({
                    "index": i,
                    "date": d_bar["date"],
                    "entry_price": round(entry_price, 2),
                    "stop_loss": round(stop_loss, 2),
                    "take_profit": round(take_profit, 2),
                    "stop_distance": round(stop_dist, 2),
                    "adr_pct": round(adr_pct * 100, 2),
                    "vol_ratio": vol_ratio,
                    "low": round(float(d_bar["low"]), 2),
                    "ema8": w_ema8_val,
                    "ema21": w_ema21_val,
                    "reclaim_level": reclaim_level,
                    "entry_type": entry_type,
                    "exit": exit_info
                })

        latest_d = daily_series[-1] if daily_series else {}
        latest_close = latest_d.get("close", 0)
        latest_w_ema8 = latest_d.get("w_ema8", 0) or 0
        latest_w_ema21 = latest_d.get("w_ema21", 0) or 0
        is_bullish = latest_w_ema8 > latest_w_ema21

        mcap, tier_label, default_vol_mult, default_r_mult = classify_market_cap(ticker)

        completed_trades = [s for s in signals if s.get("exit") is not None]
        num_completed = len(completed_trades)
        trade_pnls = [s["exit"]["exit_price"] - s["entry_price"] for s in completed_trades]

        total_net_pnl = sum(trade_pnls) if trade_pnls else 0.0
        total_points_won = sum(p for p in trade_pnls if p > 0)
        total_points_lost = sum(p for p in trade_pnls if p < 0)
        avg_pnl_per_trade = (total_net_pnl / num_completed) if num_completed > 0 else 0.0

        res = {
            "symbol": ticker.upper(),
            "adr_pct": round(adr_pct * 100, 2),
            "market_cap": mcap,
            "market_tier": tier_label,
            "default_vol_mult": default_vol_mult,
            "default_r_mult": default_r_mult,
            "daily_series": daily_series,
            "signals": signals,
            "scorecard": {
                "is_bullish": is_bullish,
                "latest_close": latest_close,
                "latest_ema8": latest_w_ema8,
                "latest_ema21": latest_w_ema21,
                "market_cap": mcap,
                "market_tier": tier_label,
                "last_signal": signals[-1] if signals else None,
                "total_net_pnl": round(total_net_pnl, 2),
                "total_points_won": round(total_points_won, 2),
                "total_points_lost": round(total_points_lost, 2),
                "avg_pnl_per_trade": round(avg_pnl_per_trade, 2),
                "completed_trades_count": num_completed
            }
        }
        print(json.dumps(res))

    except Exception as e:
        print(json.dumps({"error": str(e)}))

if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "NVDA"
    vol_threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    adr_days = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    r_multiple = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
    years = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    analyze(ticker, vol_threshold, adr_days, r_multiple, years)
