# src/utils.py
from datetime import datetime, time
import pandas as pd
import pytz

def format_large_number(num: int) -> str:
    """Format large numbers with K, M, B suffixes"""
    if num >= 1e9:
        return f"{num/1e9:.2f}B"
    elif num >= 1e6:
        return f"{num/1e6:.2f}M"
    elif num >= 1e3:
        return f"{num/1e3:.2f}K"
    else:
        return str(num)

def get_market_status() -> dict:
    """Check if US market is open"""
    ny_tz = pytz.timezone('America/New_York')
    now = datetime.now(ny_tz)
    
    # Market hours: 9:30 AM - 4:00 PM Eastern Time, Monday-Friday
    market_open = time(9, 30)
    market_close = time(16, 0)
    
    is_weekday = now.weekday() < 5
    current_time = now.time()
    is_market_hours = market_open <= current_time <= market_close
    
    is_open = is_weekday and is_market_hours
    
    if is_open:
        message = f"Trading session active until 4:00 PM ET"
    else:
        if not is_weekday:
            message = "Market closed for weekend"
        elif current_time < market_open:
            next_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
            time_to_open = next_open - now
            hours = time_to_open.seconds // 3600
            minutes = (time_to_open.seconds // 60) % 60
            message = f"Market opens in {hours}h {minutes}m"
        else:
            message = "Market closed for today"
    
    return {
        'is_open': is_open,
        'message': message
    }

def calculate_portfolio_metrics(portfolio: dict, prices: dict) -> dict:
    """Calculate portfolio metrics"""
    total_value = 0
    metrics = {}
    
    for symbol, shares in portfolio.items():
        if symbol in prices:
            current_price = prices[symbol]['regular_market_price']
            value = shares * current_price
            total_value += value
            
            metrics[symbol] = {
                'shares': shares,
                'current_price': current_price,
                'value': value
            }
    
    metrics['total_value'] = total_value
    return metrics