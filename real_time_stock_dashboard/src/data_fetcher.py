# src/data_fetcher.py
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import requests
import time
from typing import Optional, Dict, Any

class StockDataFetcher:
    """Class to fetch stock market data from various sources"""
    
    def __init__(self):
        self.cache = {}
        self.cache_duration = 60  # seconds
    
    def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Fetch current price data for a given symbol
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Extract relevant information
            current_data = {
                'symbol': symbol,
                'regular_market_price': info.get('regularMarketPrice', info.get('currentPrice', 0)),
                'regular_market_change': info.get('regularMarketChange', 0),
                'regular_market_change_percent': info.get('regularMarketChangePercent', 0),
                'regular_market_volume': info.get('regularMarketVolume', 0),
                'previous_close': info.get('regularMarketPreviousClose', info.get('previousClose', 0)),
                'open': info.get('regularMarketOpen', info.get('open', 0)),
                'day_high': info.get('regularMarketDayHigh', info.get('dayHigh', 0)),
                'day_low': info.get('regularMarketDayLow', info.get('dayLow', 0)),
                'fifty_two_week_high': info.get('fiftyTwoWeekHigh', 0),
                'fifty_two_week_low': info.get('fiftyTwoWeekLow', 0),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'dividend_yield': info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0,
                'timestamp': datetime.now()
            }
            
            return current_data
            
        except Exception as e:
            print(f"Error fetching current price for {symbol}: {str(e)}")
            return None
    
    def get_historical_data(self, symbol: str, period: str = '1mo', 
                           interval: str = '1d') -> Optional[pd.DataFrame]:
        """
        Fetch historical price data
        """
        cache_key = f"{symbol}_{period}_{interval}"
        
        # Check cache
        if cache_key in self.cache:
            cache_time, cache_data = self.cache[cache_key]
            if (datetime.now() - cache_time).seconds < self.cache_duration:
                return cache_data
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period, interval=interval)
            
            if hist.empty:
                return None
            
            # Update cache
            self.cache[cache_key] = (datetime.now(), hist)
            
            return hist
            
        except Exception as e:
            print(f"Error fetching historical data for {symbol}: {str(e)}")
            return None
    
    def get_multiple_stocks(self, symbols: list, period: str = '1d') -> Dict[str, pd.DataFrame]:
        """
        Fetch data for multiple stocks
        """
        results = {}
        for symbol in symbols:
            data = self.get_historical_data(symbol, period)
            if data is not None:
                results[symbol] = data
            time.sleep(0.5)  # Rate limiting
        return results
    
    def get_company_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Fetch comprehensive company information
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            company_info = {
                'name': info.get('longName', info.get('shortName', symbol)),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'country': info.get('country', 'N/A'),
                'website': info.get('website', 'N/A'),
                'business_summary': info.get('longBusinessSummary', 'No summary available'),
                'employees': info.get('fullTimeEmployees', 0),
                'currency': info.get('currency', 'USD')
            }
            
            return company_info
            
        except Exception as e:
            print(f"Error fetching company info for {symbol}: {str(e)}")
            return None