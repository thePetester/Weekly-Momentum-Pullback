import React from 'react';
import { ScorecardData } from '../types';
import { TrendingUp, TrendingDown, AlertCircle, ShieldAlert, Target, Calendar } from 'lucide-react';

interface ScorecardProps {
  scorecard: ScorecardData;
  adrDays: number;
  rMultiple: number;
  adrPct: number;
}

export const Scorecard: React.FC<ScorecardProps> = ({ scorecard, adrDays, rMultiple, adrPct }) => {
  const { is_bullish, latest_close, latest_ema8, latest_ema21, last_signal } = scorecard;

  const entryVal = last_signal ? `$${last_signal.entry_price.toFixed(2)}` : `$${latest_close.toFixed(2)}`;
  const stopVal = last_signal 
    ? `$${last_signal.stop_loss.toFixed(2)}` 
    : `$${(latest_close * (1 - adrPct / 100)).toFixed(2)}`;
  const targetVal = last_signal 
    ? `$${last_signal.take_profit.toFixed(2)}` 
    : `$${(latest_close * (1 + (adrPct / 100) * rMultiple)).toFixed(2)}`;

  let exitLabel = 'No trigger in window';
  if (last_signal) {
    if (last_signal.exit) {
      exitLabel = `${last_signal.exit.type === 'STOP_LOSS' ? '🔴 Stop Loss' : '⭐ Take Profit'} (${last_signal.exit.date})`;
    } else {
      exitLabel = '🟢 Active Open Position';
    }
  }

  const totalNetPnl = scorecard.total_net_pnl ?? 0;
  const totalPointsWon = scorecard.total_points_won ?? 0;
  const totalPointsLost = scorecard.total_points_lost ?? 0;
  const avgPnl = scorecard.avg_pnl_per_trade ?? 0;
  const numTrades = scorecard.completed_trades_count ?? 0;

  return (
    <div id="scorecard-panel" className="mb-6 space-y-4">
      {/* Primary Scorecard Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {/* 1. Trend State */}
        <div id="card-trend-state" className={`p-4 rounded-xl border shadow-sm transition-all bg-white ${
          is_bullish 
            ? 'border-l-4 border-l-emerald-500 border-slate-200' 
            : 'border-l-4 border-l-rose-500 border-slate-200'
        }`}>
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Weekly Trend</span>
            {is_bullish ? <TrendingUp className="w-5 h-5 text-emerald-600" /> : <TrendingDown className="w-5 h-5 text-rose-600" />}
          </div>
          <div className={`text-2xl font-bold mt-2 tracking-tight ${is_bullish ? 'text-emerald-600' : 'text-rose-600'}`}>
            {is_bullish ? 'BULLISH' : 'BEARISH'}
          </div>
          <div className="text-xs text-slate-500 mt-1 flex justify-between">
            <span>W-EMA 8: ${latest_ema8.toFixed(2)}</span>
            <span>W-EMA 21: ${latest_ema21.toFixed(2)}</span>
          </div>
        </div>

        {/* 2. Most Recent Reclaim Trigger */}
        <div id="card-recent-trigger" className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-blue-600 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Daily Reclaim</span>
            <Calendar className="w-5 h-5 text-blue-600" />
          </div>
          <div className="text-2xl font-bold mt-2 tracking-tight text-slate-900">
            {last_signal ? last_signal.date : 'None in 2Y'}
          </div>
          <div className="text-xs text-slate-500 mt-1 truncate">
            {last_signal ? `${last_signal.reclaim_level}${exitLabel ? ' | ' + exitLabel : ''}` : exitLabel}
          </div>
        </div>

        {/* 3. Daily Entry Level */}
        <div id="card-entry-level" className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-blue-600 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Daily Entry</span>
            <AlertCircle className="w-5 h-5 text-blue-600" />
          </div>
          <div className="text-2xl font-bold mt-2 tracking-tight text-blue-600">
            {entryVal}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Daily Close Price
          </div>
        </div>

        {/* 4. Stop Loss Price */}
        <div id="card-stop-loss" className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-rose-500 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Stop Loss ({adrDays}d ADR)</span>
            <ShieldAlert className="w-5 h-5 text-rose-600" />
          </div>
          <div className="text-2xl font-bold mt-2 tracking-tight text-rose-600">
            {stopVal}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            ADR Volatility: {adrPct.toFixed(2)}%
          </div>
        </div>

        {/* 5. Target Price */}
        <div id="card-target-price" className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-emerald-600 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Target ({rMultiple}R)</span>
            <Target className="w-5 h-5 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold mt-2 tracking-tight text-emerald-600">
            {targetVal}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Risk/Reward: 1:{rMultiple}
          </div>
        </div>
      </div>

      {/* Aggregate Per-Share Performance Metrics */}
      <div className="pt-2">
        <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
          <span>💰 Historical Trade Performance Aggregation (Per Share)</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Total Net Gain/Loss */}
          <div className={`p-4 rounded-xl bg-white border border-slate-200 border-l-4 ${totalNetPnl >= 0 ? 'border-l-emerald-500' : 'border-l-rose-500'} shadow-sm`}>
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Total Net Gain/Loss ($/Share)</span>
            <div className={`text-2xl font-bold mt-1 tracking-tight ${totalNetPnl >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {totalNetPnl > 0 ? `+$${totalNetPnl.toFixed(2)}` : `$${totalNetPnl.toFixed(2)}`}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Executed Exits: {numTrades} trades
            </div>
          </div>

          {/* Total Points Won */}
          <div className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-emerald-500 shadow-sm">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Total Points Won ($/Share)</span>
            <div className="text-2xl font-bold mt-1 tracking-tight text-emerald-600">
              +${totalPointsWon.toFixed(2)}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Sum of Profit Exits
            </div>
          </div>

          {/* Total Points Lost */}
          <div className="p-4 rounded-xl bg-white border border-slate-200 border-l-4 border-l-rose-500 shadow-sm">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Total Points Lost ($/Share)</span>
            <div className="text-2xl font-bold mt-1 tracking-tight text-rose-600">
              ${totalPointsLost.toFixed(2)}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Sum of Stop Loss Exits
            </div>
          </div>

          {/* Avg PnL / Share / Trade */}
          <div className={`p-4 rounded-xl bg-white border border-slate-200 border-l-4 ${avgPnl >= 0 ? 'border-l-emerald-500' : 'border-l-rose-500'} shadow-sm`}>
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Avg PnL / Share / Trade</span>
            <div className={`text-2xl font-bold mt-1 tracking-tight ${avgPnl >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {avgPnl > 0 ? `+$${avgPnl.toFixed(2)}` : `$${avgPnl.toFixed(2)}`}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Per-Trade Average ($/Share)
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
