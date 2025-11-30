import yfinance as yf
import json
import pandas as pd
from datetime import datetime, timedelta

# Configuration
ASSETS = {
    'NVDA': {'color': '#10b981', 'name': 'NVIDIA'},
    'SMCI': {'color': '#f59e0b', 'name': 'Super Micro'},
    'BTC-USD': {'color': '#f97316', 'name': 'Bitcoin', 'label': 'BTC'}
}
BENCHMARK = '^GSPC' # S&P 500
INITIAL_INVESTMENT_PER_ASSET = 10000 # $10k each

print("Fetching 6-month data...")

# Calculate start date (6 months ago)
end_date = datetime.now()
start_date = end_date - timedelta(days=180)

market_data = {
    'portfolio': {'labels': [], 'data': [], 'benchmark': []},
    'assets': {}
}

# Fetch Benchmark Data
print(f"Fetching Benchmark {BENCHMARK}...")
bench_ticker = yf.Ticker(BENCHMARK)
bench_hist = bench_ticker.history(start=start_date, end=end_date, interval="1d")

# Fetch Asset Data and Calculate Portfolio
portfolio_value_series = pd.Series(0.0, index=bench_hist.index)
total_initial_investment = 0

for ticker, info in ASSETS.items():
    label = info.get('label', ticker)
    print(f"Fetching {ticker}...")
    
    stock = yf.Ticker(ticker)
    hist = stock.history(start=start_date, end=end_date, interval="1d")
    
    if hist.empty:
        print(f"Warning: No data for {ticker}")
        continue

    # Calculate Buy Price (Price at start of 6 months)
    buy_price = hist['Close'].iloc[0]
    shares = INITIAL_INVESTMENT_PER_ASSET / buy_price
    total_initial_investment += INITIAL_INVESTMENT_PER_ASSET
    
    # Calculate Value History for this asset
    # Reindex to match benchmark dates to handle trading holidays/crypto weekends diffs
    # For simplicity, we'll align to benchmark dates (business days)
    hist_aligned = hist.reindex(bench_hist.index, method='ffill')
    asset_value_series = hist_aligned['Close'] * shares
    portfolio_value_series = portfolio_value_series.add(asset_value_series, fill_value=0)
    
    # Format OHLC Data for Candlestick Chart
    ohlc_data = []
    for date, row in hist.iterrows():
        ohlc_data.append({
            'x': date.strftime('%Y-%m-%d'), # Date
            'o': round(row['Open'], 2),
            'h': round(row['High'], 2),
            'l': round(row['Low'], 2),
            'c': round(row['Close'], 2)
        })

    market_data['assets'][label] = {
        'ohlc': ohlc_data,
        'buyPrice': round(buy_price, 2),
        'currentPrice': round(hist['Close'].iloc[-1], 2),
        'shares': round(shares, 4),
        'initialValue': INITIAL_INVESTMENT_PER_ASSET,
        'currentValue': round(hist['Close'].iloc[-1] * shares, 2),
        'color': info['color'],
        'name': info['name']
    }

# Process Portfolio vs Benchmark
# Normalize Benchmark to Total Initial Investment
bench_start_price = bench_hist['Close'].iloc[0]
bench_shares = total_initial_investment / bench_start_price
bench_value_series = bench_hist['Close'] * bench_shares

# Create Portfolio Chart Data
labels = [date.strftime('%b %d') for date in bench_hist.index]
portfolio_values = [round(x, 2) for x in portfolio_value_series.tolist()]
benchmark_values = [round(x, 2) for x in bench_value_series.tolist()]

market_data['portfolio'] = {
    'labels': labels,
    'data': portfolio_values,
    'benchmark': benchmark_values,
    'totalInitial': total_initial_investment,
    'totalCurrent': round(portfolio_value_series.iloc[-1], 2)
}

# Write to data.js
js_content = f"const marketData = {json.dumps(market_data, indent=4)};"

with open('data.js', 'w') as f:
    f.write(js_content)

print("Done! Saved to data.js")
