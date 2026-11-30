"""
Product mining with multi-source validation

DATA FLOW:
1. Start with UPC
2. Query FREE sources (SP-API, Walmart API, eBay)
3. Validate dimensions with Bedrock ($0.001)
4. Calculate credibility score
5. Write to database with provenance tracking

COST: ~$0.001 per product
"""
import logging
import time
from typing import Dict, Optional, List
from dataclasses import dataclass

from .database import SecureDatabase
from .security import (
    validate_upc,
    sanitize_product_name,
    validate_price_cents,
    validate_api_response,
    ApiSchema,
)

logger = logging.getLogger(__name__)


@dataclass
class ProductData:
    """Validated product data"""
    upc: str
    name: str
    price_cents: Optional[int]
    dimensions: Optional[Dict]  # {length, width, height, weight}
    brand_name: Optional[str]
    manufacturer: Optional[str]
    sources: List[str]  # Which APIs returned data
    credibility_score: float


class ProductMiner:
    """
    Mine product data from multiple sources
    
    SOURCES (in order):
    1. SP-API (FREE) - ASIN lookup, price, rank
    2. Walmart API (FREE) - Cross-validation
    3. eBay API (5K/day FREE) - Additional validation
    4. Bedrock ($0.001) - Dimension validation
    
    VALIDATION:
    - Format validation (UPC checksum, lengths)
    - Cross-source validation (2+ sources agree?)
    - AI validation (dimensions reasonable?)
    - Credibility scoring (0.0-1.0)
    """
    
    def __init__(self, db: SecureDatabase):
        self.db = db
    
    def mine_product(self, upc: str) -> ProductData:
        """
        Mine product data from all sources
        
        Returns: Validated product data with credibility score
        """
        # Validate UPC
        upc = validate_upc(upc)
        
        logger.info(f"Mining product: {upc}")
        
        # Query all sources
        sp_api_data = self._query_sp_api(upc)
        walmart_data = self._query_walmart_api(upc)
        ebay_data = self._query_ebay_api(upc)
        
        # Aggregate data
        product_data = self._aggregate_sources(
            upc=upc,
            sp_api=sp_api_data,
            walmart=walmart_data,
            ebay=ebay_data
        )
        
        # Validate dimensions with Bedrock
        if product_data.dimensions:
            product_data.credibility_score = self._validate_with_bedrock(
                product_data
            )
        
        # Write to database
        self._save_product(product_data)
        
        return product_data
    
    def _query_sp_api(self, upc: str) -> Optional[Dict]:
        """
        Query Amazon SP-API (FREE)
        
        INTEGRATES WITH:
        - core.spapi_bucket.pace() - Cross-process rate limiting
        - core.vault.Vault.seller_central() - Credentials
        - core.api_log.record() - Real-time telemetry
        
        Returns: Product data or None
        """
        # STEP 1: Rate limiting (REUSE existing)
        from core.spapi_bucket import pace as spapi_pace
        wait_time = spapi_pace("catalog", 0.65)  # 2 req/s = 0.5s interval, buffer to 0.65s
        
        start_time = time.time()
        
        try:
            # STEP 2: Get credentials (REUSE existing)
            from core.vault import Vault
            vault = Vault.seller_central()
            refresh_token = vault.get("SP_API_REFRESH_TOKEN")
            
            # TODO: Implement actual SP-API call
            # from sp_api import SPApi
            # sp_api = SPApi(refresh_token=refresh_token)
            # response = sp_api.get_catalog_item(upc=upc)
            
            # MOCK for now
            response = {
                'asin': 'B001O22EIE',
                'title': 'Sony PlayStation 5 Console',
                'price': 49999,
                'dimensions': {
                    'length': 39.0,
                    'width': 26.0,
                    'height': 10.4,
                    'weight': 4500
                }
            }
            
            # Validate response schema
            schema = ApiSchema(
                required=['asin', 'title'],
                types={'asin': str, 'title': str, 'price': int}
            )
            validated = validate_api_response(response, schema)
            
            # Log success (BOTH telemetry systems)
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # EXISTING: JSONL (tail-able, rotates at 16MB)
            from core.api_log import record
            record("spapi", "searchCatalogItems", status=200, ms=response_time_ms, items=1)
            
            # NEW: SQL (queryable, monitoring dashboard)
            self.db.log_api_call(
                source_type='sp_api',
                source_name='sp_api_catalog',
                success=True,
                entity_type='product',
                entity_id=upc,
                response_status=200,
                response_time_ms=response_time_ms,
                cost_usd=0.0,  # FREE
            )
            
            return validated
            
        except Exception as e:
            logger.error(f"SP-API failed for {upc}: {e}")
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # Log failure (BOTH systems)
            from core.api_log import record
            record("spapi", "searchCatalogItems", status=0, ms=response_time_ms, error=str(e))
            
            self.db.log_api_call(
                source_type='sp_api',
                source_name='sp_api_catalog',
                success=False,
                entity_type='product',
                entity_id=upc,
                response_time_ms=response_time_ms,
                error_message=str(e)
            )
            
            return None
    
    def _query_walmart_api(self, upc: str) -> Optional[Dict]:
        """
        Query Walmart API (FREE)
        
        Returns: Product data or None
        """
        start_time = time.time()
        
        try:
            # TODO: Implement Walmart API
            # response = walmart_api.get_item(upc=upc)
            
            # MOCK
            response = {
                'name': 'Sony PlayStation 5 Console',
                'price': 499.99,
                'brand': 'Sony'
            }
            
            response_time_ms = int((time.time() - start_time) * 1000)
            self.db.log_api_call(
                source_type='walmart_api',
                source_name='walmart_catalog',
                success=True,
                entity_type='product',
                entity_id=upc,
                response_status=200,
                response_time_ms=response_time_ms,
                cost_usd=0.0,  # FREE
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Walmart API failed for {upc}: {e}")
            return None
    
    def _query_ebay_api(self, upc: str) -> Optional[Dict]:
        """
        Query eBay API (5000/day FREE)
        
        Returns: Product data or None
        """
        # TODO: Implement eBay API
        return None
    
    def _aggregate_sources(
        self,
        upc: str,
        sp_api: Optional[Dict],
        walmart: Optional[Dict],
        ebay: Optional[Dict]
    ) -> ProductData:
        """
        Aggregate data from multiple sources
        
        CREDIBILITY RULES:
        - 3+ sources agree: 0.90
        - 2 sources agree: 0.80
        - 1 trusted source (SP-API): 0.70
        - 1 source only: 0.60
        """
        sources = []
        names = []
        prices = []
        
        if sp_api:
            sources.append('sp_api')
            names.append(sp_api.get('title'))
            prices.append(sp_api.get('price'))
        
        if walmart:
            sources.append('walmart')
            names.append(walmart.get('name'))
            if walmart.get('price'):
                prices.append(int(walmart['price'] * 100))  # Convert to cents
        
        if ebay:
            sources.append('ebay')
            names.append(ebay.get('name'))
            prices.append(ebay.get('price_cents'))
        
        # Pick most common name (consensus)
        name = max(set(names), key=names.count) if names else None
        
        # Pick median price
        price_cents = sorted(prices)[len(prices)//2] if prices else None
        
        # Calculate credibility
        source_count = len(sources)
        if source_count >= 3:
            credibility = 0.90
        elif source_count == 2:
            credibility = 0.80
        elif 'sp_api' in sources:
            credibility = 0.70
        else:
            credibility = 0.60
        
        # Get dimensions from SP-API (most reliable)
        dimensions = sp_api.get('dimensions') if sp_api else None
        
        # Brand
        brand = walmart.get('brand') if walmart else None
        
        return ProductData(
            upc=upc,
            name=sanitize_product_name(name) if name else "Unknown Product",
            price_cents=validate_price_cents(price_cents) if price_cents else None,
            dimensions=dimensions,
            brand_name=brand,
            manufacturer=None,
            sources=sources,
            credibility_score=credibility
        )
    
    def _validate_with_bedrock(self, product: ProductData) -> float:
        """
        Validate dimensions with Bedrock AI ($0.001)
        
        Returns: Updated credibility score
        """
        try:
            # TODO: Implement Bedrock call
            # from .bedrock import validate_dimensions
            # result = validate_dimensions(product.name, product.dimensions)
            
            # MOCK
            result = {
                'reasonable': True,
                'confidence': 0.95
            }
            
            # Log cost
            self.db.log_api_call(
                source_type='bedrock_claude',
                source_name='bedrock_dimension_validator',
                success=True,
                entity_type='product',
                entity_id=product.upc,
                cost_usd=0.001,  # $0.001 per call
            )
            
            # Boost credibility if AI confirms
            if result['reasonable']:
                return min(product.credibility_score + 0.10, 1.0)
            else:
                return product.credibility_score - 0.20
        
        except Exception as e:
            logger.error(f"Bedrock validation failed: {e}")
            return product.credibility_score
    
    def _save_product(self, product: ProductData):
        """
        Save product to database with provenance tracking
        """
        # Insert product
        product_id = self.db.insert_product(
            upc=product.upc,
            name=product.name,
            price_cents=product.price_cents,
            brand_name=product.brand_name,
            manufacturer=product.manufacturer
        )
        
        # Track provenance for each field
        for field, value in [
            ('name_canonical', product.name),
            ('observed_price_cents', product.price_cents),
            ('brand_name', product.brand_name),
        ]:
            if value is not None:
                for source in product.sources:
                    self.db.insert_field_provenance(
                        entity_type='product',
                        entity_id=product.upc,
                        field_name=field,
                        value=value,
                        source_type=source,
                        credibility_score=product.credibility_score
                    )
        
        logger.info(
            f"Saved product {product.upc}: "
            f"credibility={product.credibility_score:.2f}, "
            f"sources={product.sources}"
        )


# ============================================================================
# CLI
# ============================================================================

def main():
    """Mine a single product (for testing)"""
    import sys
    from .config import config
    
    if len(sys.argv) < 2:
        print("Usage: python -m mining.product_miner <UPC>")
        sys.exit(1)
    
    upc = sys.argv[1]
    
    # Setup
    db = SecureDatabase(config.DATABASE_PATH)
    miner = ProductMiner(db)
    
    # Mine
    product = miner.mine_product(upc)
    
    # Print results
    print(f"\n✅ Product mined: {product.name}")
    print(f"   UPC: {product.upc}")
    print(f"   Price: ${product.price_cents/100:.2f}" if product.price_cents else "   Price: Unknown")
    print(f"   Sources: {', '.join(product.sources)}")
    print(f"   Credibility: {product.credibility_score:.2f}")
    print(f"   Brand: {product.brand_name or 'Unknown'}")


if __name__ == '__main__':
    main()
