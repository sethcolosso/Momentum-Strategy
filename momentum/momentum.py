# momentum/app.py
import streamlit as st
import pandas as pd
import yfinance as yf
from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator, MACD
from ta.volatility import AverageTrueRange
import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)

st.set_page_config(page_title="Momentum + ATR", layout="wide")
st.title("Multi-Asset Momentum + ATR Strategy")
st.markdown("**BTC, AAPL, EURUSD, XOM, etc. | EMA + RSI + MACD + ATR Trailing Stop**")

# === Inputs ===
col1, col2 = st.columns(2)
with col1:
    start_date = st.date_input("Start Date", pd.to_datetime("2025-07-01"))
    end_date = st.date_input("End Date", pd.to_datetime("2025-09-17"))
with col2:
    rsi_buy_bot = st.slider("RSI Buy Bottom", 30, 70, 50)
    rsi_buy_top = st.slider("RSI Buy Top", 60, 90, 80)
    atr_mult = st.slider("ATR Stop Multiplier", 1.0, 3.0, 2.0, 0.1)

if st.button("Run Scanner", type="primary"):
    with st.spinner("Scanning 40+ assets..."):
        # === Your original logic here ===
        crypto_symbols = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "ADA-USD", "DOGE-USD"]
        tech_symbols = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "TSM", "BABA"]
        energy_symbols = ["XOM", "CVX", "BP", "TOT", "COP", "SHEL"]
        fx_symbols = ["EURUSD=X", "JPY=X", "GBPUSD=X", "AUDUSD=X", "CAD=X", "EURJPY=X", "GBPJPY=X", "EURGBP=X"]
        all_symbols = crypto_symbols + tech_symbols + energy_symbols + fx_symbols

        signals = []
        progress = st.progress(0)
        for idx, symbol in enumerate(all_symbols):
            progress.progress((idx + 1) / len(all_symbols))
            try:
                df = yf.download(symbol, start=start_date, end=end_date, progress=False)
                if df.empty or len(df) < 30: continue

                df['RSI'] = RSIIndicator(df['Close'], window=14).rsi()
                df['EMA_short'] = EMAIndicator(df['Close'], window=12).ema_indicator()
                df['EMA_long'] = EMAIndicator(df['Close'], window=26).ema_indicator()
                macd = MACD(df['Close'], window_slow=26, window_fast=12, window_sign=9)
                df['MACD_hist'] = macd.macd_diff()
                df['ATR'] = AverageTrueRange(df['High'], df['Low'], df['Close'], window=14).average_true_range()

                position = None
                entry_price = None
                trailing_stop = None

                for i in range(30, len(df)):
                    row = df.iloc[i]
                    if position is None:
                        if (row['EMA_short'] > row['EMA_long'] and
                            rsi_buy_bot <= row['RSI'] <= rsi_buy_top and
                            row['MACD_hist'] > 0):
                            position = 'long'
                            entry_price = row['Close']
                            trailing_stop = entry_price - atr_mult * row['ATR']
                            signals.append({
                                'Date': row.name.date(),
                                'Symbol': symbol,
                                'Signal': 'BUY',
                                'Price': round(row['Close'], 4),
                                'RSI': round(row['RSI'], 1)
                            })
                    else:
                        new_stop = row['Close'] - 1.5 * row['ATR']
                        trailing_stop = max(trailing_stop, new_stop)
                        if row['Close'] < trailing_stop:
                            signals.append({
                                'Date': row.name.date(),
                                'Symbol': symbol,
                                'Signal': 'SELL (Trailing)',
                                'Price': round(row['Close'], 4)
                            })
                            position = None
            except: continue

        if signals:
            df_signals = pd.DataFrame(signals)
            st.success(f"Found {len(df_signals)} signals!")
            st.dataframe(df_signals, use_container_width=True)
            csv = df_signals.to_csv(index=False)
            st.download_button("Download Signals", csv, "momentum_signals.csv", "text/csv")
        else:
            st.info("No signals found. Try adjusting parameters.")