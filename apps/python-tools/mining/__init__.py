"""
ReRoute Mining Infrastructure

Security-first, validation-first, monitoring-first data mining.

Usage:
    from mining.product_miner import ProductMiner
    from mining.database import SecureDatabase
    from mining.monitoring import MonitoringSystem
"""

__version__ = '0.1.0'
__author__ = 'ReRoute (getreroute.com)'

from .config import config
from .security import (
    validate_upc,
    validate_asin,
    sanitize_product_name,
    validate_price_cents,
    ValidationError,
    InjectionAttemptError,
)
from .database import SecureDatabase, DatabaseError
from .product_miner import ProductMiner, ProductData
from .monitoring import MonitoringSystem

__all__ = [
    'config',
    'validate_upc',
    'validate_asin',
    'sanitize_product_name',
    'validate_price_cents',
    'ValidationError',
    'InjectionAttemptError',
    'SecureDatabase',
    'DatabaseError',
    'ProductMiner',
    'ProductData',
    'MonitoringSystem',
]
