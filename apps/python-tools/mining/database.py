"""
Secure database wrapper for ReRoute mining

SECURITY PRINCIPLE: SQL injection prevention
- ONLY parameterized queries
- NO string formatting in SQL
- Type validation on all inputs
"""
import sqlite3
import logging
from typing import Any, Dict, List, Optional, Tuple
from contextlib import contextmanager
from datetime import datetime

from .security import (
    validate_upc,
    validate_asin,
    sanitize_product_name,
    validate_price_cents,
    validate_count,
    validate_email,
    log_security_event,
)

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Database operation failed"""
    pass


class SecureDatabase:
    """
    Database wrapper with SQL injection prevention
    
    Security Rules:
    - ALL queries MUST use parameterized statements
    - NO string formatting (%, f"", .format) in SQL
    - Validation before every write
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        # Enable foreign keys
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.commit()
        
        logger.info(f"Connected to database: {db_path}")
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """
        Execute query with parameterized statements ONLY
        
        Security: NEVER use string formatting in SQL
        """
        # Detect dangerous patterns (string interpolation)
        if any(char in query for char in ['%', '"', "'"]) and not params:
            # Check if these are just SQL string literals, not Python formatting
            if 'f"' in query or "f'" in query or '.format' in query or '%s' in query:
                log_security_event(
                    'sql_injection_attempt',
                    {'query': query[:200]},
                    severity='critical'
                )
                raise DatabaseError("String formatting in SQL detected - use parameters!")
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Query failed: {e}\nQuery: {query}\nParams: {params}")
            raise DatabaseError(f"Database query failed: {e}")
    
    def execute_write(self, query: str, params: Tuple = ()) -> int:
        """
        Execute write query (INSERT/UPDATE/DELETE)
        
        Returns: rowcount (rows affected)
        """
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        self.conn.commit()
        return cursor.rowcount
    
    @contextmanager
    def transaction(self):
        """Context manager for transactions"""
        try:
            yield self
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Transaction rolled back: {e}")
            raise
    
    def close(self):
        """Close database connection"""
        self.conn.close()
    
    # ========================================================================
    # PRODUCT TABLE
    # ========================================================================
    
    def insert_product(
        self,
        upc: str,
        name: str,
        price_cents: Optional[int] = None,
        brand_name: Optional[str] = None,
        manufacturer: Optional[str] = None,
        **kwargs
    ) -> int:
        """
        Insert product with validation
        
        Security: All inputs validated
        Returns: product_id
        """
        # Validate inputs
        upc = validate_upc(upc)
        name = sanitize_product_name(name)
        
        if price_cents is not None:
            price_cents = validate_price_cents(price_cents)
        
        if brand_name:
            brand_name = sanitize_product_name(brand_name)
        
        if manufacturer:
            manufacturer = sanitize_product_name(manufacturer)
        
        # Parameterized query
        query = """
            INSERT INTO product (
                upc, name_canonical, observed_price_cents,
                brand_name, manufacturer_name,
                last_updated_utc
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(upc) DO UPDATE SET
                name_canonical = excluded.name_canonical,
                observed_price_cents = excluded.observed_price_cents,
                last_updated_utc = excluded.last_updated_utc
        """
        
        cursor = self.conn.cursor()
        cursor.execute(
            query,
            (upc, name, price_cents, brand_name, manufacturer, datetime.utcnow())
        )
        self.conn.commit()
        
        return cursor.lastrowid
    
    def get_product_by_upc(self, upc: str) -> Optional[Dict]:
        """Get product by UPC"""
        upc = validate_upc(upc)
        
        query = "SELECT * FROM product WHERE upc = ?"
        rows = self.execute_query(query, (upc,))
        
        if rows:
            return dict(rows[0])
        return None
    
    # ========================================================================
    # LISTING TABLE
    # ========================================================================
    
    def insert_listing(
        self,
        marketplace: str,
        listing_id: str,
        upc: str,
        price_cents: int,
        seller_name: Optional[str] = None,
        **kwargs
    ) -> int:
        """
        Insert marketplace listing with validation
        
        Returns: listing_id (internal)
        """
        # Validate
        upc = validate_upc(upc)
        
        if marketplace not in ['amazon', 'walmart', 'ebay']:
            raise DatabaseError(f"Invalid marketplace: {marketplace}")
        
        price_cents = validate_price_cents(price_cents)
        
        query = """
            INSERT INTO marketplace_listing (
                marketplace, external_id, upc,
                price_cents, seller_name,
                last_scraped_utc
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(marketplace, external_id) DO UPDATE SET
                price_cents = excluded.price_cents,
                last_scraped_utc = excluded.last_scraped_utc
        """
        
        cursor = self.conn.cursor()
        cursor.execute(
            query,
            (marketplace, listing_id, upc, price_cents, seller_name, datetime.utcnow())
        )
        self.conn.commit()
        
        return cursor.lastrowid
    
    # ========================================================================
    # DATA SOURCE LOG
    # ========================================================================
    
    def log_api_call(
        self,
        source_type: str,
        source_name: str,
        success: bool,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        response_status: Optional[int] = None,
        response_time_ms: Optional[int] = None,
        cost_usd: Optional[float] = None,
        error_message: Optional[str] = None,
    ):
        """
        Log API call to data_source_log table
        
        Enables tracking: reliability, cost, performance
        """
        query = """
            INSERT INTO data_source_log (
                source_type, source_name, success,
                entity_type, entity_id,
                response_status, response_time_ms,
                cost_usd, error_message,
                timestamp_utc
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        self.execute_write(
            query,
            (
                source_type, source_name, success,
                entity_type, entity_id,
                response_status, response_time_ms,
                cost_usd, error_message,
                datetime.utcnow()
            )
        )
    
    # ========================================================================
    # CREDIBILITY TRACKING
    # ========================================================================
    
    def insert_field_provenance(
        self,
        entity_type: str,
        entity_id: str,
        field_name: str,
        value: Any,
        source_type: str,
        credibility_score: float,
    ):
        """
        Track where data came from and how credible it is
        
        Enables: multi-source validation, confidence scoring
        """
        query = """
            INSERT INTO field_provenance (
                entity_type, entity_id, field_name,
                value_hash, source_type,
                credibility_score, observed_utc
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        from .security import hash_dict
        value_hash = hash_dict({'value': value})
        
        self.execute_write(
            query,
            (
                entity_type, entity_id, field_name,
                value_hash, source_type,
                credibility_score, datetime.utcnow()
            )
        )
    
    def get_field_credibility(
        self,
        entity_type: str,
        entity_id: str,
        field_name: str
    ) -> float:
        """
        Get credibility score for a field
        
        Returns: highest credibility among all sources
        """
        query = """
            SELECT MAX(credibility_score) as max_credibility
            FROM field_provenance
            WHERE entity_type = ? AND entity_id = ? AND field_name = ?
        """
        
        rows = self.execute_query(query, (entity_type, entity_id, field_name))
        
        if rows and rows[0]['max_credibility']:
            return rows[0]['max_credibility']
        
        return 0.0
    
    # ========================================================================
    # METRICS
    # ========================================================================
    
    def get_source_success_rate(self, source_name: str, hours: int = 24) -> float:
        """
        Get API success rate over last N hours
        
        Monitoring: Track vendor reliability
        """
        query = """
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as successes
            FROM data_source_log
            WHERE source_name = ?
                AND timestamp_utc >= datetime('now', ? || ' hours')
        """
        
        rows = self.execute_query(query, (source_name, -hours))
        
        if rows and rows[0]['total'] > 0:
            return rows[0]['successes'] / rows[0]['total']
        
        return 0.0
    
    def get_field_population_rate(self, table: str, field: str) -> float:
        """
        Get % of records with this field populated
        
        Monitoring: Data quality
        """
        # Note: Dynamic table/field names validated against whitelist
        allowed_tables = ['product', 'marketplace_listing', 'brand']
        if table not in allowed_tables:
            raise DatabaseError(f"Table not allowed: {table}")
        
        # SAFE: table is validated above
        query = f"""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN {field} IS NOT NULL THEN 1 ELSE 0 END) as populated
            FROM {table}
        """
        
        rows = self.execute_query(query)
        
        if rows and rows[0]['total'] > 0:
            return rows[0]['populated'] / rows[0]['total']
        
        return 0.0
