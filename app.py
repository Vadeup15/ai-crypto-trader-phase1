import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "paper_trading.db"
INITIAL_CASH = 10_000.00
SYMBOLS = {"BTC": "BTC-USD", "ETH": "ETH-USD"}
COINBASE_API = "https://api.exchange.coinbase.com"

st.set_page_config(page_title="AI Crypto Trader", page_icon="₿", layout="centered")

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS account (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                cash REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                symbol TEXT PRIMARY KEY,
                quantity REAL NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                side TEXT NOT NULL,
                asset TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                notional REAL NOT NULL
            )
        """)
        conn.execute("INSERT OR IGNORE INTO account (id, cash) VALUES (1, ?)", (INITIAL_CASH,))
        for asset in SYMBOLS:
            conn.execute("INSERT OR IGNORE INTO positions (symbol, quantity) VALUES (?, 0)", (asset,))

def get_prices():
    prices = {}
    errors = []
    for asset, pair in SYMBOLS.items():
        try:
            response = requests.get(
                f"{COINBASE_API}/products/{pair}/ticker",
                timeout=8,
                headers={"User-Agent": "AI-Crypto-Trader-Phase1/1.0"},
            )
            response.raise_for_status()
            prices[asset] = float(response.json()["price"])
        except Exception as exc:
            errors.append(f"{asset}: {exc}")
    return prices, errors

def account_state():
    with db() as conn:
        cash = conn.execute("SELECT cash FROM account WHERE id=1").fetchone()["cash"]
        positions = {
            row["symbol"]: row["quantity"]
            for row in conn.execute("SELECT symbol, quantity FROM positions")
        }
        trades = pd.read_sql_query(
            "SELECT timestamp, side, asset, quantity, price, notional FROM trades ORDER BY id DESC LIMIT 100",
            conn,
        )
    return float(cash), positions, trades

def place_paper_trade(side, asset, quantity, price):
    if quantity <= 0:
        return False, "Quantity must be greater than zero."
    if price <= 0:
        return False, "A valid market price is required."
    notional = quantity * price
    with db() as conn:
        account = conn.execute("SELECT cash FROM account WHERE id=1").fetchone()
        cash = float(account["cash"])
        position = conn.execute(
            "SELECT quantity FROM positions WHERE symbol=?", (asset,)
        ).fetchone()
        held = float(position["quantity"])
        if side == "BUY":
            if notional > cash:
                return False, f"Insufficient virtual cash. Available: ${cash:,.2f}."
            conn.execute("UPDATE account SET cash = cash - ? WHERE id=1", (notional,))
            conn.execute(
                "UPDATE positions SET quantity = quantity + ? WHERE symbol=?",
                (quantity, asset),
            )
        elif side == "SELL":
            if quantity > held + 1e-12:
                return False, f"Insufficient {asset}. You hold {held:.8f}."
            conn.execute("UPDATE account SET cash = cash + ? WHERE id=1", (notional,))
            conn.execute(
                "UPDATE positions SET quantity = quantity - ? WHERE symbol=?",
                (quantity, asset),
            )
        else:
            return False, "Unsupported order side."
        conn.execute(
            """INSERT INTO trades (timestamp, side, asset, quantity, price, notional)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                side, asset, quantity, price, notional,
            ),
        )
    return True, f"Paper {side.lower()} filled: {quantity:.8f} {asset} at ${price:,.2f}."

init_db()

st.title("₿ AI Crypto Trader")
st.caption("Phase 1 • Mobile-friendly paper trading • No real orders")

st.warning(
    "SIMULATION ONLY — This app uses public market prices and a virtual account. "
    "It cannot connect to an exchange account or place real trades."
)

with st.sidebar:
    st.header("Controls")
    if st.button("Refresh market prices", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption("Market data source: Coinbase Exchange public ticker API.")
    st.caption("Virtual starting balance: $10,000 USD.")

prices, price_errors = get_prices()
if price_errors:
    st.error("Some prices could not be loaded. Check your connection and refresh.")
    for err in price_errors:
        st.caption(err)

cash, positions, trades = account_state()
market_value = sum(positions.get(asset, 0.0) * prices.get(asset, 0.0) for asset in SYMBOLS)
equity = cash + market_value

st.subheader("Account overview")
c1, c2 = st.columns(2)
c1.metric("Virtual equity", f"${equity:,.2f}")
c2.metric("Available cash", f"${cash:,.2f}")
c3, c4 = st.columns(2)
c3.metric("Crypto value", f"${market_value:,.2f}")
c4.metric("Closed / open orders", f"{len(trades)} recorded")

st.subheader("Live market")
for asset in SYMBOLS:
    if asset in prices:
        st.metric(f"{asset} / USDT", f"${prices[asset]:,.2f}")
    else:
        st.metric(f"{asset} / USDT", "Unavailable")

st.subheader("Paper trade")
st.caption("Orders execute immediately in the simulator at the latest fetched ticker price. Fees and slippage are not yet modeled.")
with st.form("paper_trade_form"):
    asset = st.selectbox("Asset", list(SYMBOLS.keys()))
    side = st.radio("Order", ["BUY", "SELL"], horizontal=True)
    quantity = st.number_input(
        "Quantity",
        min_value=0.00000001,
        value=0.001 if asset == "BTC" else 0.01,
        step=0.001,
        format="%.8f",
    )
    submitted = st.form_submit_button("Submit paper order", use_container_width=True)
    if submitted:
        if asset not in prices:
            st.error("No current price is available. Refresh prices and try again.")
        else:
            ok, message = place_paper_trade(side, asset, float(quantity), prices[asset])
            if ok:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

st.subheader("Your positions")
position_rows = []
for asset in SYMBOLS:
    qty = positions.get(asset, 0.0)
    px = prices.get(asset)
    position_rows.append({
        "Asset": asset,
        "Quantity": f"{qty:.8f}",
        "Last price": f"${px:,.2f}" if px is not None else "Unavailable",
        "Market value": f"${qty * px:,.2f}" if px is not None else "Unavailable",
    })
st.dataframe(pd.DataFrame(position_rows), use_container_width=True, hide_index=True)

st.subheader("Recent paper trades")
if trades.empty:
    st.info("No paper trades yet. Your first simulated order will appear here.")
else:
    display = trades.copy()
    display["quantity"] = display["quantity"].map(lambda x: f"{x:.8f}")
    display["price"] = display["price"].map(lambda x: f"${x:,.2f}")
    display["notional"] = display["notional"].map(lambda x: f"${x:,.2f}")
    st.dataframe(display, use_container_width=True, hide_index=True)

st.divider()
st.caption(
    "Phase 1 prototype. No fees, spread, slippage, tax accounting, stop-loss engine, "
    "or strategy automation yet. Do not treat simulated results as evidence of future returns."
)
st.caption(f"Database file: {DB_PATH.name} • App version: 0.1.0")
