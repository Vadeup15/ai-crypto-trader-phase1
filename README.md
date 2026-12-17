# AI Crypto Trader — Phase 1

A mobile-friendly Streamlit paper-trading prototype for BTC and ETH. It fetches public ticker prices from Coinbase Exchange and stores simulated orders and balances in SQLite.

## Safety and scope

- Simulation only. No exchange account, API key, wallet, or real order execution.
- Starting virtual cash: $10,000.
- Spot only; no leverage or short selling.
- Initial version does not model fees, spread, slippage, stop losses, or taxes.
- SQLite is suitable for this prototype, not reliable persistent storage for a production cloud trading service. Some hosting platforms may reset local files on redeploy/restart. Before relying on trade history, migrate to managed PostgreSQL.
- This app is a prototype, not investment advice or a profit guarantee.

## Deploy from an iPhone (recommended beginner route)

You can deploy from a phone browser using GitHub and Streamlit Community Cloud.

1. Download and unzip `ai_crypto_trader_phase1.zip`.
2. Sign in or create a GitHub account at https://github.com.
3. Create a new repository named `ai-crypto-trader-phase1`.
4. Upload the contents of this folder to the repository root:
   - `app.py`
   - `requirements.txt`
   - `README.md`
   - `.streamlit/config.toml`
5. Open https://share.streamlit.io and sign in with GitHub.
6. Choose **Create app**, select your repository and branch, and set the main file path to `app.py`.
7. Press **Deploy**. When deployment completes, open the `streamlit.app` URL on your iPhone and optionally use Safari's **Share → Add to Home Screen**.

Official instructions:
- https://docs.streamlit.io/deploy/streamlit-community-cloud
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Important hosting limitation

Streamlit Community Cloud is appropriate for a free prototype/dashboard. It is not a 24/7 trading worker guarantee. For later always-on automation, use a separate always-on worker and managed database. Do not try to keep a free app awake with artificial traffic.

## Local run (optional)

```bash
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows PowerShell
pip install -r requirements.txt
streamlit run app.py
```

## Phase 1 test checklist

- Dashboard loads.
- BTC and ETH prices appear (if Coinbase Exchange public API is reachable).
- Buy a small amount in paper mode.
- Verify virtual cash decreases and position increases.
- Sell part of the position.
- Verify cash increases and position decreases.
- Refresh/reopen and confirm trade history remains in the current app instance.
- Attempt to sell more than held; the app should reject it.

## Next phases

1. Add historical OHLCV data and charts.
2. Add a backtesting engine with fees and slippage.
3. Add deterministic risk controls.
4. Add paper strategy execution and monitoring.
5. Add AI research agents only after the deterministic foundation is tested.
6. Add a separate live-trading adapter only after extensive paper validation and explicit authorization.
