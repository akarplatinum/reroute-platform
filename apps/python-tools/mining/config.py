"""
Configuration for ReRoute Data Mining Infrastructure
"""
import os
from dataclasses import dataclass
from typing import Dict

@dataclass
class Config:
    """Central configuration"""
    
    # Database
    DATABASE_PATH: str = os.getenv('REROUTE_DB_PATH', './reroute.db')
    
    # AWS
    AWS_REGION: str = os.getenv('AWS_REGION', 'us-east-1')
    
    # SP-API
    SP_API_REFRESH_TOKEN: str = os.getenv('SP_API_REFRESH_TOKEN')
    SP_API_CLIENT_ID: str = os.getenv('SP_API_CLIENT_ID')
    SP_API_CLIENT_SECRET: str = os.getenv('SP_API_CLIENT_SECRET')
    SP_API_RATE_LIMIT: float = 5.0  # requests per second
    
    # Walmart API
    WALMART_API_KEY: str = os.getenv('WALMART_API_KEY')
    WALMART_RATE_LIMIT: float = 10.0
    
    # eBay API
    EBAY_APP_ID: str = os.getenv('EBAY_APP_ID')
    EBAY_RATE_LIMIT_DAILY: int = 5000
    
    # Firecrawl
    FIRECRAWL_API_KEY: str = os.getenv('FIRECRAWL_API_KEY')
    
    # Google Custom Search (for manufacturer URLs)
    GOOGLE_API_KEY: str = os.getenv('GOOGLE_API_KEY')
    GOOGLE_CSE_ID: str = os.getenv('GOOGLE_CSE_ID')
    
    # Hunter.io (email finding)
    HUNTER_API_KEY: str = os.getenv('HUNTER_API_KEY')
    HUNTER_FREE_LIMIT: int = 25  # per month
    
    # Credibility Thresholds
    CREDIBILITY_AUTO_APPROVE: float = 0.80
    CREDIBILITY_PUBLISH: float = 0.70
    CREDIBILITY_REVIEW: float = 0.60
    
    # Rate Limiting
    RATE_LIMIT_SLEEP_MS: int = 200  # milliseconds between requests
    
    # Batch Sizes
    BATCH_SIZE_PRODUCTS: int = 100
    BATCH_SIZE_LISTINGS: int = 50
    
    # ML Model
    ML_MODEL_PATH: str = './models/revenue_predictor_v1.txt'
    ML_MODEL_CONFIDENCE_THRESHOLD: float = 0.60
    
    # Logging
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = './logs/mining.log'

config = Config()
