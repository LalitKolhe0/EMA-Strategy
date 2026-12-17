# EMA Strategy
Public Streamlit screener with protected manual updates. Two tables, three columns each.

## Setup
1. Create a Supabase project and a **private** Storage bucket `ema-history`. Keep the service-role key secret; never commit it.
2. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml`, fill in values and choose a strong password. Enable updates only after confirming data rights, especially for public derived results. Yahoo Finance is not a licensed public redistribution feed by default.
3. Python 3.11: `python -m venv .venv`, activate it, `pip install -r requirements.txt`, `streamlit run app.py`.
4. For cloud deployment, push this folder to your GitHub repository (excluding secrets). In Streamlit Community Cloud create a public app pointing to `app.py`; paste TOML into advanced secrets settings. Select Python 3.11. Open Admin and initialize the data after authorization.

## Logic and limitations
EMA 21/55/100/200 on adjusted closes; spread = 100*(max-min)/mean; price distance = 100*abs(close-mean)/mean. Compressed: both <= T. Converging: T < spread <= 2T, distance <= 2T, and negative fitted slopes for spread and price distance since latest confirmed local spread peak. Peak uses five candles each side and at least 10% contraction; these are provisional engineering defaults, not validated trading rules. At least 200 candles required; more warmup is preferable. No signals or fundamental filters.

15/30-minute requests use 60 days, hourly 730 days, daily max; provider may reject these limits. Weekly derived from daily, 4H from session-aligned hourly candles including shortened final bar. Completed candles only. Incremental updates overlap recent data and preserve older rows. Full refresh merges available history, not a destructive reset. Historical adjusted prices may change after corporate actions; older retained intraday data may need reconciliation. Missing candles are not imputed; 4H bars require all expected hourly timestamps. Other gaps are not exhaustively validated. Failed pairs are excluded from the new snapshot; coverage count is displayed. Current constituents only, not a historical universe.

Initial scan makes roughly 2,000 requests and may exceed provider throttling, hosting runtime or free storage quotas. No guarantee of zero cost or full coverage. Test locally first; cloud admin updates may be interrupted. Storage is per-symbol Parquet, snapshot is small. No live integration or deployment was performed in the development environment. Do not publish until data-use permissions are verified. Public visitors only read cached snapshot; admin password and server-side key are never sent to browser. For production use stronger authentication and a separate update worker with locking/retries.
