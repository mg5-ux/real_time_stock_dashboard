# app.py
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import time
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.data_fetcher import StockDataFetcher
from src.indicators import TechnicalIndicators
from src.utils import format_large_number, get_market_status

# Page configuration
st.set_page_config(
    page_title="Real-Time Stock Market Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem !important;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
        padding: 1rem;
        background: linear-gradient(90deg, #1E88E5 0%, #42a5f5 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 2px 2px 10px rgba(0,0,0,0.1);
    }
    .stock-positive {
        color: #00C853;
        font-weight: bold;
    }
    .stock-negative {
        color: #D32F2F;
        font-weight: bold;
    }
    .info-text {
        font-size: 0.9rem;
        color: #666;
        text-align: center;
    }
    .stProgress > div > div > div > div {
        background-color: #1E88E5;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'data_fetcher' not in st.session_state:
    st.session_state.data_fetcher = StockDataFetcher()
if 'indicators' not in st.session_state:
    st.session_state.indicators = TechnicalIndicators()
if 'previous_prices' not in st.session_state:
    st.session_state.previous_prices = {}
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = False
if 'refresh_interval' not in st.session_state:
    st.session_state.refresh_interval = 60
if 'selected_stocks' not in st.session_state:
    st.session_state.selected_stocks = ['AAPL', 'MSFT', 'GOOGL']

# Title
st.markdown('<h1 class="main-header">📊 Real-Time Stock Market Dashboard</h1>', 
            unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    
    # Stock selection
    st.markdown("### 📋 Select Stocks")
    
    # Popular stocks
    popular_stocks = {
        'Technology': ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'AMD', 'INTC'],
        'Finance': ['JPM', 'BAC', 'WFC', 'GS', 'MS'],
        'Healthcare': ['JNJ', 'PFE', 'MRK', 'ABBV', 'UNH'],
        'Consumer': ['AMZN', 'TSLA', 'WMT', 'PG', 'KO', 'PEP'],
        'Energy': ['XOM', 'CVX', 'COP', 'SLB']
    }
    
    # Category selection
    selected_category = st.selectbox("Select Category", list(popular_stocks.keys()))
    
    # Multi-select for stocks
    selected_symbols = st.multiselect(
        "Choose stocks to track",
        popular_stocks[selected_category],
        default=st.session_state.selected_stocks[:3] if st.session_state.selected_stocks else ['AAPL']
    )
    
    if selected_symbols:
        st.session_state.selected_stocks = selected_symbols
    
    # Custom symbol input
    custom_symbol = st.text_input("Add custom symbol (e.g., TSLA)", "").upper()
    if custom_symbol and custom_symbol not in st.session_state.selected_stocks:
        if st.button("Add Symbol"):
            st.session_state.selected_stocks.append(custom_symbol)
            st.rerun()
    
    st.markdown("---")
    
    # Time period selection
    st.markdown("### 📅 Time Period")
    period = st.selectbox(
        "Select data range",
        ['1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y'],
        index=2
    )
    
    # Interval selection
    interval = st.selectbox(
        "Select interval",
        ['1m', '2m', '5m', '15m', '30m', '60m', '1d'],
        index=2
    )
    
    st.markdown("---")
    
    # Auto-refresh settings
    st.markdown("### 🔄 Auto Refresh")
    auto_refresh = st.toggle("Enable auto-refresh", st.session_state.auto_refresh)
    if auto_refresh != st.session_state.auto_refresh:
        st.session_state.auto_refresh = auto_refresh
    
    if st.session_state.auto_refresh:
        refresh_interval = st.slider(
            "Refresh interval (seconds)",
            min_value=10,
            max_value=300,
            value=st.session_state.refresh_interval,
            step=10
        )
        st.session_state.refresh_interval = refresh_interval
    
    st.markdown("---")
    
    # Display settings
    st.markdown("### 🎨 Display Settings")
    show_volume = st.checkbox("Show Volume", value=True)
    show_indicators = st.checkbox("Show Technical Indicators", value=True)
    
    if show_indicators:
        indicators_to_show = st.multiselect(
            "Select indicators",
            ['SMA 20', 'SMA 50', 'EMA 20', 'RSI', 'MACD', 'Bollinger Bands'],
            default=['SMA 20', 'SMA 50']
        )
    
    st.markdown("---")
    
    # Market status
    market_status = get_market_status()
    if market_status:
        st.markdown(f"### 📊 Market Status")
        if market_status['is_open']:
            st.success(f"🟢 Market is OPEN\n{market_status['message']}")
        else:
            st.warning(f"🔴 Market is CLOSED\n{market_status['message']}")

# Main content
if not st.session_state.selected_stocks:
    st.warning("Please select at least one stock to track.")
    st.stop()

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Live Dashboard", 
    "📊 Technical Analysis", 
    "📋 Portfolio Tracker",
    "📰 News & Insights"
])

# Tab 1: Live Dashboard
with tab1:
    # Header with last update time
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"### 🎯 Tracking: {', '.join(st.session_state.selected_stocks)}")
    with col2:
        last_update = st.empty()
    with col3:
        if st.session_state.auto_refresh:
            st.info(f"🔄 Auto-refresh every {st.session_state.refresh_interval}s")
    
    # Create placeholder for data
    data_placeholder = st.empty()
    
    # Fetch and display data
    try:
        with st.spinner('Fetching live data...'):
            # Fetch current data for all selected stocks
            current_data = {}
            historical_data = {}
            
            for symbol in st.session_state.selected_stocks:
                # Get current price
                current = st.session_state.data_fetcher.get_current_price(symbol)
                if current:
                    current_data[symbol] = current
                
                # Get historical data
                hist = st.session_state.data_fetcher.get_historical_data(
                    symbol, period=period, interval=interval
                )
                if hist is not None and not hist.empty:
                    historical_data[symbol] = hist
            
            # Display current prices in a grid
            st.markdown("### 💰 Current Prices")
            
            # Create metrics grid
            num_cols = min(3, len(current_data))
            cols = st.columns(num_cols)
            
            for idx, (symbol, data) in enumerate(current_data.items()):
                col_idx = idx % num_cols
                
                with cols[col_idx]:
                    # Calculate change
                    prev_close = data.get('previous_close', data['regular_market_price'])
                    current_price = data['regular_market_price']
                    change = current_price - prev_close
                    change_percent = (change / prev_close) * 100
                    
                    # Store for comparison
                    if symbol in st.session_state.previous_prices:
                        old_price = st.session_state.previous_prices[symbol]
                        price_change = current_price - old_price
                    else:
                        price_change = 0
                    
                    st.session_state.previous_prices[symbol] = current_price
                    
                    # Create metric with color
                    if change >= 0:
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3>{symbol}</h3>
                            <h2>${current_price:.2f}</h2>
                            <p class="stock-positive">▲ ${change:.2f} ({change_percent:.2f}%)</p>
                            <p class="info-text">Vol: {format_large_number(data.get('regular_market_volume', 0))}</p>
                            <p class="info-text">Day Range: ${data.get('day_low', 0):.2f} - ${data.get('day_high', 0):.2f}</p>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3>{symbol}</h3>
                            <h2>${current_price:.2f}</h2>
                            <p class="stock-negative">▼ ${abs(change):.2f} ({change_percent:.2f}%)</p>
                            <p class="info-text">Vol: {format_large_number(data.get('regular_market_volume', 0))}</p>
                            <p class="info-text">Day Range: ${data.get('day_low', 0):.2f} - ${data.get('day_high', 0):.2f}</p>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Display charts
            st.markdown("### 📈 Price Charts")
            
            # Create subplots for each stock
            for symbol in historical_data.keys():
                st.markdown(f"#### {symbol}")
                
                data = historical_data[symbol].copy()
                
                # Create figure with secondary y-axis
                fig = make_subplots(
                    rows=2, cols=1,
                    shared_xaxes=True,
                    vertical_spacing=0.05,
                    row_heights=[0.7, 0.3]
                )
                
                # Add candlestick chart
                fig.add_trace(
                    go.Candlestick(
                        x=data.index,
                        open=data['Open'],
                        high=data['High'],
                        low=data['Low'],
                        close=data['Close'],
                        name="Price",
                        showlegend=False
                    ),
                    row=1, col=1
                )
                
                # Add volume bars
                if show_volume:
                    colors = ['red' if data['Close'].iloc[i] < data['Open'].iloc[i] 
                             else 'green' for i in range(len(data))]
                    
                    fig.add_trace(
                        go.Bar(
                            x=data.index,
                            y=data['Volume'],
                            name="Volume",
                            marker_color=colors,
                            showlegend=False
                        ),
                        row=2, col=1
                    )
                
                # Add technical indicators
                if show_indicators:
                    if 'SMA 20' in indicators_to_show:
                        sma20 = st.session_state.indicators.sma(data['Close'], 20)
                        fig.add_trace(
                            go.Scatter(
                                x=data.index,
                                y=sma20,
                                name="SMA 20",
                                line=dict(color='orange', width=1)
                            ),
                            row=1, col=1
                        )
                    
                    if 'SMA 50' in indicators_to_show:
                        sma50 = st.session_state.indicators.sma(data['Close'], 50)
                        fig.add_trace(
                            go.Scatter(
                                x=data.index,
                                y=sma50,
                                name="SMA 50",
                                line=dict(color='blue', width=1)
                            ),
                            row=1, col=1
                        )
                    
                    if 'EMA 20' in indicators_to_show:
                        ema20 = st.session_state.indicators.ema(data['Close'], 20)
                        fig.add_trace(
                            go.Scatter(
                                x=data.index,
                                y=ema20,
                                name="EMA 20",
                                line=dict(color='purple', width=1)
                            ),
                            row=1, col=1
                        )
                    
                    if 'Bollinger Bands' in indicators_to_show:
                        upper, middle, lower = st.session_state.indicators.bollinger_bands(data['Close'])
                        fig.add_trace(
                            go.Scatter(
                                x=data.index,
                                y=upper,
                                name="BB Upper",
                                line=dict(color='gray', width=1, dash='dash')
                            ),
                            row=1, col=1
                        )
                        fig.add_trace(
                            go.Scatter(
                                x=data.index,
                                y=lower,
                                name="BB Lower",
                                line=dict(color='gray', width=1, dash='dash'),
                                fill='tonexty'
                            ),
                            row=1, col=1
                        )
                
                # Update layout
                fig.update_layout(
                    title=f"{symbol} Price Movement",
                    yaxis_title="Price ($)",
                    xaxis_rangeslider_visible=False,
                    height=600,
                    template="plotly_dark",
                    hovermode='x unified'
                )
                
                if show_volume:
                    fig.update_yaxes(title_text="Volume", row=2, col=1)
                
                fig.update_xaxes(title_text="Date", row=2, col=1)
                
                # Display chart
                st.plotly_chart(fig, use_container_width=True)
                
                # Key statistics
                col1, col2, col3, col4 = st.columns(4)
                latest = data.iloc[-1]
                
                with col1:
                    st.metric("Latest Close", f"${latest['Close']:.2f}")
                with col2:
                    st.metric("Day High", f"${latest['High']:.2f}")
                with col3:
                    st.metric("Day Low", f"${latest['Low']:.2f}")
                with col4:
                    st.metric("Volume", format_large_number(latest['Volume']))
                
                st.markdown("---")
            
            # Update last update time
            last_update.info(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
    except Exception as e:
        st.error(f"Error fetching data: {str(e)}")
    
    # Auto-refresh logic
    if st.session_state.auto_refresh:
        time.sleep(st.session_state.refresh_interval)
        st.rerun()

# Tab 2: Technical Analysis
with tab2:
    st.markdown("### 📊 Technical Indicators Analysis")
    
    if st.session_state.selected_stocks:
        selected_stock = st.selectbox(
            "Select stock for technical analysis",
            st.session_state.selected_stocks
        )
        
        # Fetch more historical data for technical analysis
        tech_data = st.session_state.data_fetcher.get_historical_data(
            selected_stock, period='6mo', interval='1d'
        )
        
        if tech_data is not None and not tech_data.empty:
            # Calculate all indicators
            closes = tech_data['Close']
            
            # RSI
            rsi = st.session_state.indicators.rsi(closes)
            
            # MACD
            macd, signal, hist = st.session_state.indicators.macd(closes)
            
            # Create RSI chart
            fig_rsi = go.Figure()
            fig_rsi.add_trace(go.Scatter(
                x=tech_data.index,
                y=rsi,
                name="RSI",
                line=dict(color='purple')
            ))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green")
            fig_rsi.update_layout(
                title="Relative Strength Index (RSI)",
                yaxis_title="RSI",
                height=300,
                template="plotly_dark"
            )
            st.plotly_chart(fig_rsi, use_container_width=True)
            
            # Create MACD chart
            fig_macd = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                                     vertical_spacing=0.05,
                                     row_heights=[0.6, 0.4])
            
            fig_macd.add_trace(go.Scatter(
                x=tech_data.index,
                y=macd,
                name="MACD",
                line=dict(color='blue')
            ), row=1, col=1)
            
            fig_macd.add_trace(go.Scatter(
                x=tech_data.index,
                y=signal,
                name="Signal",
                line=dict(color='red')
            ), row=1, col=1)
            
            fig_macd.add_trace(go.Bar(
                x=tech_data.index,
                y=hist,
                name="Histogram",
                marker_color=['green' if x >= 0 else 'red' for x in hist]
            ), row=2, col=1)
            
            fig_macd.update_layout(
                title="MACD Indicator",
                height=500,
                template="plotly_dark",
                hovermode='x unified'
            )
            
            st.plotly_chart(fig_macd, use_container_width=True)
            
            # Signal table
            st.markdown("### 📈 Trading Signals")
            
            latest_rsi = rsi.iloc[-1]
            latest_macd = macd.iloc[-1]
            latest_signal = signal.iloc[-1]
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if latest_rsi > 70:
                    st.error(f"RSI: {latest_rsi:.2f} - OVERBOUGHT")
                elif latest_rsi < 30:
                    st.success(f"RSI: {latest_rsi:.2f} - OVERSOLD")
                else:
                    st.info(f"RSI: {latest_rsi:.2f} - NEUTRAL")
            
            with col2:
                if latest_macd > latest_signal:
                    st.success(f"MACD: BULLISH CROSSOVER")
                else:
                    st.error(f"MACD: BEARISH CROSSOVER")
            
            with col3:
                price_trend = "BULLISH" if closes.iloc[-1] > closes.iloc[-5] else "BEARISH"
                if price_trend == "BULLISH":
                    st.success(f"Price Trend: {price_trend}")
                else:
                    st.error(f"Price Trend: {price_trend}")
    else:
        st.warning("Please select stocks in the sidebar first.")

# Tab 3: Portfolio Tracker
with tab3:
    st.markdown("### 📋 Virtual Portfolio Tracker")
    
    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = {}
    
    # Portfolio management
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("#### Add Transaction")
        
        trade_symbol = st.selectbox(
            "Symbol",
            st.session_state.selected_stocks,
            key="trade_symbol"
        )
        
        trade_type = st.radio("Trade Type", ["BUY", "SELL"])
        
        shares = st.number_input("Number of Shares", min_value=1, value=10)
        
        # Get current price
        if trade_symbol:
            current_price_data = st.session_state.data_fetcher.get_current_price(trade_symbol)
            if current_price_data:
                current_price = current_price_data['regular_market_price']
                st.info(f"Current Price: ${current_price:.2f}")
                total = shares * current_price
                st.write(f"Total Value: ${total:,.2f}")
        
        if st.button("Execute Trade"):
            if trade_symbol:
                if trade_type == "BUY":
                    if trade_symbol in st.session_state.portfolio:
                        st.session_state.portfolio[trade_symbol] += shares
                    else:
                        st.session_state.portfolio[trade_symbol] = shares
                    st.success(f"Bought {shares} shares of {trade_symbol}")
                else:  # SELL
                    if trade_symbol in st.session_state.portfolio:
                        if st.session_state.portfolio[trade_symbol] >= shares:
                            st.session_state.portfolio[trade_symbol] -= shares
                            if st.session_state.portfolio[trade_symbol] == 0:
                                del st.session_state.portfolio[trade_symbol]
                            st.success(f"Sold {shares} shares of {trade_symbol}")
                        else:
                            st.error("Insufficient shares")
                    else:
                        st.error("No shares to sell")
                st.rerun()
    
    with col2:
        st.markdown("#### Current Portfolio")
        
        if st.session_state.portfolio:
            portfolio_data = []
            total_value = 0
            
            for symbol, shares in st.session_state.portfolio.items():
                current_price_data = st.session_state.data_fetcher.get_current_price(symbol)
                if current_price_data:
                    current_price = current_price_data['regular_market_price']
                    value = shares * current_price
                    total_value += value
                    
                    portfolio_data.append({
                        'Symbol': symbol,
                        'Shares': shares,
                        'Current Price': f"${current_price:.2f}",
                        'Value': f"${value:,.2f}"
                    })
            
            if portfolio_data:
                st.table(pd.DataFrame(portfolio_data))
                st.metric("Total Portfolio Value", f"${total_value:,.2f}")
            else:
                st.info("Could not fetch current prices for portfolio stocks")
        else:
            st.info("Your portfolio is empty. Use the form to add some stocks!")

# Tab 4: News & Insights
with tab4:
    st.markdown("### 📰 Latest Market News")
    
    if st.session_state.selected_stocks:
        for symbol in st.session_state.selected_stocks[:3]:  # Show news for first 3 stocks
            try:
                stock = yf.Ticker(symbol)
                news = stock.news
                
                if news:
                    st.markdown(f"#### {symbol} News")
                    
                    for article in news[:3]:  # Show first 3 articles per stock
                        with st.expander(article.get('title', 'News Article')):
                            st.write(f"**Publisher:** {article.get('publisher', 'Unknown')}")
                            st.write(f"**Published:** {datetime.fromtimestamp(article.get('providerPublishTime', 0))}")
                            if 'link' in article:
                                st.markdown(f"[Read full article]({article['link']})")
                            st.markdown("---")
                else:
                    st.info(f"No recent news for {symbol}")
            except Exception as e:
                st.warning(f"Could not fetch news for {symbol}")
    else:
        st.warning("Select stocks to see related news")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        <p>Data provided by Yahoo Finance | Dashboard refreshes automatically when enabled</p>
        <p>⚠️ This is for educational purposes only. Not financial advice.</p>
    </div>
    """,
    unsafe_allow_html=True
)