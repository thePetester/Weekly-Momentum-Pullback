import React from 'react';
import Plot from 'react-plotly.js';
import { AnalysisResult, Signal } from '../types';

interface ChartContainerProps {
  data: AnalysisResult;
  rMultiple: number;
}

export const ChartContainer: React.FC<ChartContainerProps> = ({ data, rMultiple }) => {
  const { symbol, daily_series, signals } = data;

  const dates = daily_series.map((d) => d.date);
  const opens = daily_series.map((d) => d.open);
  const highs = daily_series.map((d) => d.high);
  const lows = daily_series.map((d) => d.low);
  const closes = daily_series.map((d) => d.close);
  const volumes = daily_series.map((d) => d.volume);
  const wEma8s = daily_series.map((d) => d.w_ema8);
  const wEma21s = daily_series.map((d) => d.w_ema21);
  const volSmas = daily_series.map((d) => d.vol_sma20);

  const volColors = closes.map((c, idx) => (c >= opens[idx] ? '#089981' : '#f23645'));

  // Buy Signal Markers (Daily Reclaims)
  const sigDates = signals.map((s) => s.date);
  const sigLows = signals.map((s) => s.low * 0.985);
  const sigTexts = signals.map(
    (s) => `DAILY BUY RECLAIM (${s.entry_type || 'Base Entry'}) @ $${s.entry_price}<br>Level: ${s.reclaim_level}<br>Stop: $${s.stop_loss}<br>Target: $${s.take_profit}`
  );

  // Exit Signal Markers
  const stopDates: string[] = [];
  const stopPrices: number[] = [];
  const stopTexts: string[] = [];

  const targetDates: string[] = [];
  const targetPrices: number[] = [];
  const targetTexts: string[] = [];

  signals.forEach((s) => {
    if (s.exit) {
      if (s.exit.type === 'STOP_LOSS') {
        stopDates.push(s.exit.date);
        stopPrices.push(s.exit.candle_high * 1.015);
        stopTexts.push(
          `🛑 STOP LOSS HIT on ${s.exit.date}<br>Daily Entry: $${s.entry_price} (${s.date})<br>Stop Loss: $${s.stop_loss}<br>Low Reached: $${s.exit.candle_low}`
        );
      } else if (s.exit.type === 'TAKE_PROFIT') {
        targetDates.push(s.exit.date);
        targetPrices.push(s.exit.candle_high * 1.02);
        targetTexts.push(
          `🎯 TAKE PROFIT HIT on ${s.exit.date}<br>Daily Entry: $${s.entry_price} (${s.date})<br>Target: $${s.take_profit}<br>High Reached: $${s.exit.candle_high}`
        );
      }
    }
  });

  const traces: any[] = [
    // 1. Candlestick Trace (Daily Aggregation)
    {
      type: 'candlestick',
      x: dates,
      open: opens,
      high: highs,
      low: lows,
      close: closes,
      name: 'Daily Price',
      increasing: { line: { color: '#089981', width: 1 }, fillcolor: '#089981' },
      decreasing: { line: { color: '#f23645', width: 1 }, fillcolor: '#f23645' },
      xaxis: 'x',
      yaxis: 'y',
    },
    // 2. Overlaid Weekly 8 EMA (Orange)
    {
      type: 'scatter',
      mode: 'lines',
      x: dates,
      y: wEma8s,
      name: 'Weekly 8 EMA',
      line: { color: '#ff9800', width: 2 },
      xaxis: 'x',
      yaxis: 'y',
    },
    // 3. Overlaid Weekly 21 EMA (Blue)
    {
      type: 'scatter',
      mode: 'lines',
      x: dates,
      y: wEma21s,
      name: 'Weekly 21 EMA',
      line: { color: '#2563eb', width: 2 },
      xaxis: 'x',
      yaxis: 'y',
    },
    // 4. Daily Reclaim Buy Signal Markers (Green Upward Triangles)
    {
      type: 'scatter',
      mode: 'markers',
      x: sigDates,
      y: sigLows,
      name: 'Daily Reclaim Buy Signal',
      marker: {
        symbol: 'triangle-up',
        size: 14,
        color: '#10b981',
        line: { color: '#065f46', width: 1.5 },
      },
      text: sigTexts,
      hoverinfo: 'text',
      xaxis: 'x',
      yaxis: 'y',
    },
  ];

  // Add Exit Markers if present
  if (stopDates.length > 0) {
    traces.push({
      type: 'scatter',
      mode: 'markers',
      x: stopDates,
      y: stopPrices,
      name: 'Stop Loss Hit 🔴',
      marker: {
        symbol: 'triangle-down',
        size: 15,
        color: '#ef4444',
        line: { color: '#991b1b', width: 1.5 },
      },
      text: stopTexts,
      hoverinfo: 'text',
      xaxis: 'x',
      yaxis: 'y',
    });
  }

  if (targetDates.length > 0) {
    traces.push({
      type: 'scatter',
      mode: 'markers',
      x: targetDates,
      y: targetPrices,
      name: 'Take Profit Hit ⭐',
      marker: {
        symbol: 'star',
        size: 16,
        color: '#059669',
        line: { color: '#064e3b', width: 1.5 },
      },
      text: targetTexts,
      hoverinfo: 'text',
      xaxis: 'x',
      yaxis: 'y',
    });
  }

  // Volume Subplot Traces (Daily Volume + 20-Day SMA)
  traces.push(
    {
      type: 'bar',
      x: dates,
      y: volumes,
      name: 'Daily Volume',
      marker: { color: volColors },
      opacity: 0.85,
      xaxis: 'x',
      yaxis: 'y2',
    },
    {
      type: 'scatter',
      mode: 'lines',
      x: dates,
      y: volSmas,
      name: '20-Day Vol Avg',
      line: { color: '#475569', width: 2 },
      xaxis: 'x',
      yaxis: 'y2',
    }
  );

  // Active Signal Risk Geometry Lines & Shading
  const lastSignal: Signal | null = signals.length > 0 ? signals[signals.length - 1] : null;
  const layoutShapes: any[] = [];

  if (lastSignal) {
    const sigIdx = lastSignal.index;
    const endIdx = lastSignal.exit ? lastSignal.exit.index : dates.length - 1;
    const activeDates = dates.slice(sigIdx, endIdx + 1);

    const entryP = lastSignal.entry_price;
    const stopP = lastSignal.stop_loss;
    const targetP = lastSignal.take_profit;

    // Entry Line (Blue Dotted)
    traces.push({
      type: 'scatter',
      mode: 'lines',
      x: activeDates,
      y: Array(activeDates.length).fill(entryP),
      name: `Daily Entry ($${entryP})`,
      line: { color: '#2563eb', width: 2, dash: 'dot' },
      xaxis: 'x',
      yaxis: 'y',
    });

    // Stop Loss Line (Red Dashed)
    traces.push({
      type: 'scatter',
      mode: 'lines',
      x: activeDates,
      y: Array(activeDates.length).fill(stopP),
      name: `Stop Loss ($${stopP})`,
      line: { color: '#dc2626', width: 2, dash: 'dash' },
      xaxis: 'x',
      yaxis: 'y',
    });

    // Take Profit Line (Green Dashed)
    traces.push({
      type: 'scatter',
      mode: 'lines',
      x: activeDates,
      y: Array(activeDates.length).fill(targetP),
      name: `Target ($${targetP})`,
      line: { color: '#16a34a', width: 2, dash: 'dash' },
      xaxis: 'x',
      yaxis: 'y',
    });

    if (activeDates.length > 0) {
      // Risk Zone Rectangle
      layoutShapes.push({
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: activeDates[0],
        y0: stopP,
        x1: activeDates[activeDates.length - 1],
        y1: entryP,
        fillcolor: 'rgba(220, 38, 38, 0.08)',
        line: { width: 0 },
      });

      // Reward Zone Rectangle
      layoutShapes.push({
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: activeDates[0],
        y0: entryP,
        x1: activeDates[activeDates.length - 1],
        y1: targetP,
        fillcolor: 'rgba(22, 163, 74, 0.08)',
        line: { width: 0 },
      });
    }
  }

  return (
    <div id="chart-container" className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm mb-6 overflow-hidden">
      <div className="flex items-center justify-between mb-3 px-1">
        <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
          <span>🕯️ {symbol} Daily Price, Weekly EMA Trend & Daily Reclaim Exit Markers</span>
        </h3>
        <span className="text-xs text-slate-500 bg-slate-100 border border-slate-200 px-3 py-1 rounded-md font-mono">
          Clean Light Theme (plotly_white)
        </span>
      </div>

      <Plot
        data={traces}
        layout={{
          autosize: true,
          height: 750,
          template: 'plotly_white',
          paper_bgcolor: '#ffffff',
          plot_bgcolor: '#ffffff',
          font: { color: '#1e293b', family: 'system-ui, sans-serif' },
          margin: { l: 50, r: 40, t: 30, b: 40 },
          grid: { rows: 2, columns: 1, subplots: [['xy'], ['xy2']], roworder: 'top to bottom' },
          xaxis: {
            type: 'category',
            rangeslider: { visible: false },
            gridcolor: '#e2e8f0',
            zerolinecolor: '#cbd5e1',
            tickangle: -45,
            showgrid: true,
          },
          yaxis: {
            domain: [0.35, 1.0], // Price occupies top 65% height
            title: { text: 'Price (USD)' },
            gridcolor: '#e2e8f0',
            zerolinecolor: '#cbd5e1',
            showgrid: true,
          },
          yaxis2: {
            domain: [0.0, 0.30], // Volume occupies bottom 35% height (with 0.05 gap)
            title: { text: 'Volume (35% Subplot)' },
            gridcolor: '#e2e8f0',
            zerolinecolor: '#cbd5e1',
            showgrid: true,
          },
          legend: {
            orientation: 'h',
            y: 1.05,
            x: 1,
            xanchor: 'right',
            font: { size: 11, color: '#1e293b' },
          },
          shapes: layoutShapes,
          hovermode: 'x unified',
        }}
        useResizeHandler={true}
        style={{ width: '100%', height: '100%' }}
        config={{ responsive: true, displayModeBar: true, displaylogo: false }}
      />
    </div>
  );
};
