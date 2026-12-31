import React, { useState, useEffect } from 'react';
import { AnalysisResult, ParamsState } from './types';
import { Scorecard } from './components/Scorecard';
import { ChartContainer } from './components/ChartContainer';
import { SignalTable } from './components/SignalTable';
import { StreamlitCodeViewer } from './components/StreamlitCodeViewer';
import {
  TrendingUp,
  Sliders,
  Play,
  FileCode,
  Search,
  RefreshCw,
  AlertTriangle,
  Zap,
  Info
} from 'lucide-react';

const PRESET_TICKERS = ['NVDA', 'AAPL', 'TSLA', 'AMD', 'MSFT', 'AMZN', 'META', 'SPY', 'QQQ'];

function getMarketCapDefaultMultiplier(ticker: string, mcap?: number) {
  const knownMcaps: Record<string, number> = {
    NVDA: 3_100_000_000_000,
    AAPL: 3_400_000_000_000,
    MSFT: 3_300_000_000_000,
    AMZN: 2_100_000_000_000,
    GOOGL: 2_200_000_000_000,
    META: 1_300_000_000_000,
    TSLA: 750_000_000_000,
    AMD: 240_000_000_000,
    SPY: 550_000_000_000,
    QQQ: 290_000_000_000,
  };

  const val = mcap || knownMcaps[ticker.toUpperCase()] || 0;
  let defaultMult = 2.5;
  let defaultRMult = 3.0;
  let tierLabel = 'Small/Micro Cap (< $2B)';

  if (val >= 200_000_000_000) {
    tierLabel = 'Mega Cap (≥ $200B)';
    defaultMult = 1.2;
    defaultRMult = 2.0;
  } else if (val >= 10_000_000_000) {
    tierLabel = 'Large Cap ($10B to $200B)';
    defaultMult = 1.5;
    defaultRMult = 2.0;
  } else if (val >= 2_000_000_000) {
    tierLabel = 'Mid Cap ($2B to $10B)';
    defaultMult = 1.8;
    defaultRMult = 2.5;
  } else if (val > 0) {
    tierLabel = 'Small/Micro Cap (< $2B)';
    defaultMult = 2.5;
    defaultRMult = 3.0;
  } else {
    tierLabel = 'Unclassified (< $2B)';
    defaultMult = 2.5;
    defaultRMult = 3.0;
  }

  let mcapLabel = 'N/A';
  if (val >= 1e12) mcapLabel = `$${(val / 1e12).toFixed(2)}T`;
  else if (val >= 1e9) mcapLabel = `$${(val / 1e9).toFixed(2)}B`;
  else if (val >= 1e6) mcapLabel = `$${(val / 1e6).toFixed(2)}M`;
  else if (val > 0) mcapLabel = `$${val.toLocaleString()}`;

  return { val, mcapLabel, tierLabel, defaultMult, defaultRMult };
}

export default function App() {
  const [params, setParams] = useState<ParamsState>({
    ticker: 'NVDA',
    volThreshold: 1.2,
    adrDays: 15,
    rMultiple: 2.0,
    years: 2,
  });

  const [inputTicker, setInputTicker] = useState<string>('NVDA');
  const [data, setData] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [showCodeModal, setShowCodeModal] = useState<boolean>(false);

  const mcapInfo = getMarketCapDefaultMultiplier(inputTicker, data?.scorecard?.market_cap);

  const fetchData = async (p: ParamsState) => {
    setLoading(true);
    setError(null);
    try {
      const url = `/api/analyze?ticker=${encodeURIComponent(p.ticker)}&vol_thresh=${p.volThreshold}&adr_days=${p.adrDays}&r_mult=${p.rMultiple}&years=${p.years}`;
      const res = await fetch(url);
      const json = await res.json();

      if (!res.ok || json.error) {
        throw new Error(json.error || `Failed to analyze ticker ${p.ticker}`);
      }

      setData(json);
    } catch (err: any) {
      setError(err.message || 'An error occurred fetching market data.');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData(params);
  }, []);

  const handleApply = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const formatted = inputTicker.trim().toUpperCase() || 'NVDA';
    const info = getMarketCapDefaultMultiplier(formatted);
    const newParams = { ...params, ticker: formatted, volThreshold: info.defaultMult, rMultiple: info.defaultRMult };
    setParams(newParams);
    fetchData(newParams);
  };

  const handlePresetSelect = (sym: string) => {
    setInputTicker(sym);
    const info = getMarketCapDefaultMultiplier(sym);
    const newParams = { ...params, ticker: sym, volThreshold: info.defaultMult, rMultiple: info.defaultRMult };
    setParams(newParams);
    fetchData(newParams);
  };

  return (
    <div id="app-root" className="min-h-screen bg-slate-50 text-slate-800 flex flex-col font-sans selection:bg-blue-600 selection:text-white">
      {/* Top Header Bar */}
      <header id="main-header" className="border-b border-slate-200 bg-white/90 backdrop-blur-md sticky top-0 z-40 px-4 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-blue-50 text-blue-600 border border-blue-200">
            <TrendingUp className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
              Weekly Multi-Timeframe Pullback Dashboard
              <span className="text-xs px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 font-mono">
                Streamlit MTF Engine + Clean Light Theme
              </span>
            </h1>
            <p className="text-xs text-slate-500">
              Quantitative multi-timeframe screening: Weekly EMA trend & volume expansion triggers with Daily EMA reclaim entries
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            id="btn-view-streamlit-code"
            onClick={() => setShowCodeModal(true)}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white transition-all shadow-sm"
          >
            <FileCode className="w-4 h-4 text-emerald-400" />
            View Streamlit Code (app.py)
          </button>
        </div>
      </header>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col lg:flex-row overflow-hidden">
        {/* Sidebar Controls */}
        <aside id="sidebar-controls" className="w-full lg:w-80 bg-white border-b lg:border-b-0 lg:border-r border-slate-200 p-5 flex flex-col shrink-0 shadow-sm">
          <div className="flex items-center gap-2 mb-6 text-slate-600 font-bold uppercase text-xs tracking-wider border-b border-slate-100 pb-3">
            <Sliders className="w-4 h-4 text-blue-600" />
            <span>Parameters & Controls</span>
          </div>

          <form onSubmit={handleApply} className="space-y-5">
            {/* Ticker Input */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Ticker Symbol
              </label>
              <div className="relative">
                <input
                  id="input-ticker"
                  type="text"
                  value={inputTicker}
                  onChange={(e) => setInputTicker(e.target.value)}
                  placeholder="e.g. NVDA, AAPL"
                  className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3.5 py-2 text-sm text-slate-900 font-mono uppercase focus:outline-none focus:border-blue-600 focus:bg-white transition-all"
                />
                <button
                  type="submit"
                  className="absolute right-1.5 top-1.5 bottom-1.5 px-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold transition-colors flex items-center"
                >
                  <Search className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Ticker Quick Presets */}
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {PRESET_TICKERS.map((sym) => (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => handlePresetSelect(sym)}
                    className={`px-2 py-0.5 rounded text-[11px] font-mono transition-colors ${
                      params.ticker === sym
                        ? 'bg-blue-600 text-white font-bold'
                        : 'bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200'
                    }`}
                  >
                    {sym}
                  </button>
                ))}
              </div>

              {/* Market Cap Metadata Card */}
              <div className="mt-3 p-3 rounded-lg bg-slate-50 border border-slate-200 shadow-2xs">
                <div className="flex justify-between items-center text-xs font-bold text-slate-800">
                  <span className="text-[10px] uppercase tracking-wider text-slate-500 font-sans">Market Cap Metadata</span>
                  <span className="font-mono text-slate-900">{mcapInfo.mcapLabel}</span>
                </div>
                <div className="flex justify-between items-center mt-1 text-xs">
                  <span className="text-blue-600 font-semibold text-[11px]">{mcapInfo.tierLabel}</span>
                  <span className="text-[10px] text-slate-500 font-mono">
                    Defaults: <b className="text-slate-800">Vol {mcapInfo.defaultMult.toFixed(1)}x</b> | <b className="text-slate-800">R-Mult {mcapInfo.defaultRMult.toFixed(1)}x</b>
                  </span>
                </div>
              </div>
            </div>

            {/* Historical Lookback (Years) Slider */}
            <div>
              <div className="flex justify-between items-center mb-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Historical Lookback (Years)
                </label>
                <span className="text-xs font-mono font-bold text-blue-600">
                  {params.years} {params.years === 1 ? 'Year' : 'Years'}
                </span>
              </div>
              <input
                id="slider-years-lookback"
                type="range"
                min="2"
                max="10"
                step="1"
                value={params.years}
                onChange={(e) => setParams({ ...params, years: parseInt(e.target.value, 10) })}
                className="w-full accent-blue-600 bg-slate-200 rounded-lg h-2 cursor-pointer"
              />
              <span className="text-[10px] text-slate-500 mt-1 block">
                Select backtest timeframe window (2 to 10 years)
              </span>
            </div>

            {/* Volume Spike Threshold */}
            <div>
              <div className="flex justify-between items-center mb-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Volume Spike Threshold
                </label>
                <span className="text-xs font-mono font-bold text-blue-600">
                  {params.volThreshold.toFixed(1)}x
                </span>
              </div>
              <input
                id="slider-vol-threshold"
                type="range"
                min="1.0"
                max="5.0"
                step="0.1"
                value={params.volThreshold}
                onChange={(e) => setParams({ ...params, volThreshold: parseFloat(e.target.value) })}
                className="w-full accent-blue-600 bg-slate-200 rounded-lg h-2 cursor-pointer"
              />
              <span className="text-[10px] text-slate-500 mt-1 block">
                Requires weekly volume ≥ {params.volThreshold.toFixed(1)}x of 20-week avg on a green week (Close &gt; Open)
              </span>
            </div>

            {/* Stop Loss Basis (ADR) */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Stop Loss Basis (ADR)
              </label>
              <select
                id="select-adr-days"
                value={params.adrDays}
                onChange={(e) => setParams({ ...params, adrDays: parseInt(e.target.value, 10) })}
                className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-sm text-slate-800 focus:outline-none focus:border-blue-600 font-mono"
              >
                <option value={8}>8-day ADR</option>
                <option value={15}>15-day ADR</option>
                <option value={21}>21-day ADR</option>
              </select>
              <span className="text-[10px] text-slate-500 mt-1 block">
                Fetches daily data to calculate average percentage daily range
              </span>
            </div>

            {/* Take Profit Multiplier (R-Multiple) */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Take Profit Multiplier (R-Multiple)
              </label>
              <select
                id="select-r-multiple"
                value={params.rMultiple}
                onChange={(e) => setParams({ ...params, rMultiple: parseFloat(e.target.value) })}
                className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-sm text-slate-800 focus:outline-none focus:border-blue-600 font-mono"
              >
                <option value={1.0}>1.0x (1:1 Risk/Reward)</option>
                <option value={1.5}>1.5x (1:1.5 Risk/Reward)</option>
                <option value={2.0}>2.0x (1:2 Risk/Reward)</option>
                <option value={2.5}>2.5x (1:2.5 Risk/Reward)</option>
                <option value={3.0}>3.0x (1:3 Risk/Reward)</option>
                <option value={3.5}>3.5x (1:3.5 Risk/Reward)</option>
                <option value={4.0}>4.0x (1:4 Risk/Reward)</option>
                <option value={4.5}>4.5x (1:4.5 Risk/Reward)</option>
                <option value={5.0}>5.0x (1:5 Risk/Reward)</option>
              </select>
            </div>

            {/* Run Button */}
            <button
              id="btn-run-analysis"
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl text-sm font-bold bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white transition-all shadow-md shadow-blue-500/20 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  Running Screening...
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 fill-current" />
                  Run Analysis
                </>
              )}
            </button>
          </form>

          {/* Strategy Info Box */}
          <div className="mt-auto pt-6 border-t border-slate-200 text-xs text-slate-600 space-y-2">
            <div className="font-semibold text-slate-800 flex items-center gap-1.5">
              <Zap className="w-4 h-4 text-amber-500" />
              <span>Signal & Exit Conditions</span>
            </div>
            <ul className="list-disc pl-4 space-y-1 text-[11px] text-slate-600">
              <li>Weekly Setup: W-EMA 8 &gt; 21 + Green Vol Spike</li>
              <li>Pullback: Weekly Low touches W-EMA 8/21</li>
              <li>Trajectory: Target W-EMA Slope ≥ 0 (Flat/Curling Up)</li>
              <li>Daily Reclaim Entry: Daily Close &gt; Weekly EMA</li>
              <li>Daily Stop Exit: Daily Low ≤ Stop Price 🛑</li>
              <li>Daily Target Exit: Daily High ≥ Target Price ⭐</li>
            </ul>
          </div>
        </aside>

        {/* Dashboard Main Workspace */}
        <main id="main-workspace" className="flex-1 p-4 lg:p-6 overflow-y-auto bg-slate-50">
          {error && (
            <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold">Error Processing Request:</span>
                <p className="mt-1 text-xs text-rose-700">{error}</p>
              </div>
            </div>
          )}

          {loading ? (
            <div className="h-96 flex flex-col items-center justify-center text-slate-500 gap-3 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
              <p className="text-sm font-semibold text-slate-700">Fetching 2Y weekly historical stock data for {params.ticker}...</p>
              <p className="text-xs text-slate-500">Calculating EMAs, 20-week volume moving averages, and exit state machine</p>
            </div>
          ) : data ? (
            <>
              {/* Scorecard */}
              <Scorecard
                scorecard={data.scorecard}
                adrDays={params.adrDays}
                rMultiple={params.rMultiple}
                adrPct={data.adr_pct}
              />

              {/* Chart */}
              <ChartContainer data={data} rMultiple={params.rMultiple} />

              {/* Signals Table */}
              <SignalTable signals={data.signals} symbol={data.symbol} years={params.years} />
            </>
          ) : (
            <div className="h-96 flex flex-col items-center justify-center text-slate-500 gap-2">
              <Info className="w-8 h-8 text-slate-400" />
              <p className="text-sm">Select a ticker and click "Run Analysis"</p>
            </div>
          )}
        </main>
      </div>

      {/* Streamlit app.py Code Viewer Modal */}
      <StreamlitCodeViewer isOpen={showCodeModal} onClose={() => setShowCodeModal(false)} />
    </div>
  );
}
