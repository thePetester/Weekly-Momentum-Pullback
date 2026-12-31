import React from 'react';
import { Signal } from '../types';
import { Layers, ArrowUpRight, ArrowDownRight, Star } from 'lucide-react';

interface SignalTableProps {
  signals: Signal[];
  symbol: string;
  years?: number;
}

export const SignalTable: React.FC<SignalTableProps> = ({ signals, symbol, years = 2 }) => {
  return (
    <div id="signal-table-panel" className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm mb-6">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
        <div>
          <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
            <Layers className="w-5 h-5 text-blue-600" />
            <span>Historical Daily Reclaim Buy & Exit Signal Log ({years}-Year Window)</span>
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Confirmed weekly EMA trend setups, green volume expansion, daily EMA reclaims, and daily forward exit evaluations for {symbol}
          </p>
        </div>
        <span className="text-xs font-semibold px-3 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
          {signals.length} {signals.length === 1 ? 'Signal' : 'Signals'} Detected
        </span>
      </div>

      {signals.length === 0 ? (
        <div className="p-8 text-center bg-slate-50 rounded-xl border border-slate-200 text-slate-500 text-sm">
          No daily reclaim buy signals met all parameter thresholds in the {years}-year window for {symbol}. Try adjusting volume spike threshold or selected ADR.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-700">
            <thead className="text-xs uppercase bg-slate-100 text-slate-600 border-b border-slate-200 font-semibold">
              <tr>
                <th className="py-3 px-4">Daily Date</th>
                <th className="py-3 px-4">Entry Type</th>
                <th className="py-3 px-4">Reclaim Level</th>
                <th className="py-3 px-4">Daily Entry Close ($)</th>
                <th className="py-3 px-4">Stop Loss ($)</th>
                <th className="py-3 px-4">Target Price ($)</th>
                <th className="py-3 px-4">Risk Dist ($)</th>
                <th className="py-3 px-4">ADR Vol (%)</th>
                <th className="py-3 px-4">Exit Status</th>
                <th className="py-3 px-4">Exit Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 font-mono text-xs">
              {signals.map((s, idx) => {
                const ex = s.exit;
                return (
                  <tr key={idx} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 px-4 font-semibold text-emerald-700 flex items-center gap-1.5">
                      <ArrowUpRight className="w-4 h-4 text-emerald-600" />
                      {s.date}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold border ${
                        s.entry_type === 'Secondary Re-entry'
                          ? 'bg-purple-50 text-purple-700 border-purple-200'
                          : 'bg-slate-100 text-slate-700 border-slate-300'
                      }`}>
                        {s.entry_type || 'Base Entry'}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
                        {s.reclaim_level}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-bold text-slate-900">${s.entry_price.toFixed(2)}</td>
                    <td className="py-3 px-4 text-rose-600 font-medium">${s.stop_loss.toFixed(2)}</td>
                    <td className="py-3 px-4 text-emerald-600 font-medium">${s.take_profit.toFixed(2)}</td>
                    <td className="py-3 px-4 text-slate-600">${s.stop_distance.toFixed(2)}</td>
                    <td className="py-3 px-4 text-slate-600">{s.adr_pct.toFixed(2)}%</td>
                    <td className="py-3 px-4">
                      {ex ? (
                        ex.type === 'STOP_LOSS' ? (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                            <ArrowDownRight className="w-3.5 h-3.5" />
                            Stop Loss Hit
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <Star className="w-3.5 h-3.5 fill-current" />
                            Take Profit Hit
                          </span>
                        )
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-700 border border-slate-300">
                          Active Open
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      {ex ? ex.date : '-'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
