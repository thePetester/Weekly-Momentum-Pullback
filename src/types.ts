export interface DailyBar {
  ts: number;
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  vol_sma20: number | null;
  w_date: string | null;
  w_open: number | null;
  w_close: number | null;
  w_low: number | null;
  w_volume: number | null;
  w_ema8: number | null;
  w_ema21: number | null;
  w_vol_sma20: number | null;
}

export interface ExitSignal {
  type: 'STOP_LOSS' | 'TAKE_PROFIT';
  index: number;
  date: string;
  exit_price: number;
  candle_low: number;
  candle_high: number;
}

export interface Signal {
  index: number;
  date: string;
  entry_price: number;
  stop_loss: number;
  take_profit: number;
  stop_distance: number;
  adr_pct: number;
  vol_ratio: number;
  low: number;
  ema8: number;
  ema21: number;
  reclaim_level: string;
  entry_type?: string;
  exit: ExitSignal | null;
}

export interface ScorecardData {
  is_bullish: boolean;
  latest_close: number;
  latest_ema8: number;
  latest_ema21: number;
  market_cap?: number;
  market_tier?: string;
  last_signal: Signal | null;
  total_net_pnl?: number;
  total_points_won?: number;
  total_points_lost?: number;
  avg_pnl_per_trade?: number;
  completed_trades_count?: number;
}

export interface AnalysisResult {
  symbol: string;
  adr_pct: number;
  daily_series: DailyBar[];
  signals: Signal[];
  scorecard: ScorecardData;
}

export interface ParamsState {
  ticker: string;
  volThreshold: number;
  adrDays: number;
  rMultiple: number;
  years: number;
}
