import express from "express";
import path from "path";
import fs from "fs";
import { execFile } from "child_process";
import { createServer as createViteServer } from "vite";

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json());

  // API Endpoint: Stock Momentum Analysis
  app.get("/api/analyze", (req, res) => {
    const ticker = String(req.query.ticker || "NVDA").trim().toUpperCase();
    const volThreshold = String(req.query.vol_thresh || "2.0");
    const adrDays = String(req.query.adr_days || "15");
    const rMultiple = String(req.query.r_mult || "2.0");
    const years = String(req.query.years || "2");

    const scriptPath = path.join(process.cwd(), "stock_analyzer.py");

    execFile(
      "python3",
      [scriptPath, ticker, volThreshold, adrDays, rMultiple, years],
      { timeout: 15000, maxBuffer: 10 * 1024 * 1024 },
      (error, stdout, stderr) => {
        if (error) {
          console.error("Python stock_analyzer error:", error, stderr);
          return res.status(500).json({
            error: `Failed to analyze ticker '${ticker}': ${stderr || error.message}`
          });
        }

        try {
          const data = JSON.parse(stdout);
          if (data.error) {
            return res.status(400).json({ error: data.error });
          }
          return res.json(data);
        } catch (parseError) {
          console.error("JSON parse error:", parseError, stdout);
          return res.status(500).json({ error: "Invalid response format from python analyzer" });
        }
      }
    );
  });

  // API Endpoint: Get single-file Streamlit source code (app.py)
  app.get("/api/streamlit-code", (req, res) => {
    try {
      const appPyPath = path.join(process.cwd(), "app.py");
      const code = fs.readFileSync(appPyPath, "utf-8");
      res.json({ code });
    } catch (err: any) {
      res.status(500).json({ error: "Failed to read app.py source code" });
    }
  });

  // Vite middleware setup for development
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Server running on http://0.0.0.0:${PORT}`);
  });
}

startServer();
