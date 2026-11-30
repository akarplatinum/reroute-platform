"""
Security validation layer for ReRoute mining infrastructure

SECURITY PRINCIPLE: Never trust external data
- All inputs validated before DB writes
- All API responses sanitized
- All user input escaped
"""
import re
import json
import hashlib
import logging
from typing import Any, Dict, List, Optional
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Raised when validation fails"""
    pass

class InjectionAttemptError(ValidationError):
    """Raised when injection pattern detected"""
    pass

# ============================================================================
# UPC VALIDATION
# ============================================================================

def validate_upc(upc: str) -> str:
    """
    Validate UPC format and checksum
    
    Security: Prevents injection via malformed UPCs
    Format: 12 digits exactly
    
    Raises:
        ValidationError: Invalid format or checksum
    """
    if not upc or not isinstance(upc, str):
        raise ValidationError("UPC must be non-empty string")
    
    # Remove whitespace
    upc = upc.strip()
    
    # Check format (12 digits only)
    if not re.match(r'^\d{12}$', upc):
        raise ValidationError(f"Invalid UPC format: {upc}")
    
    # Validate checksum
    digits = [int(d) for d in upc]
    check_sum = sum(digits[::2]) * 3 + sum(digits[1::2])
    
    if check_sum % 10 != 0:
        raise ValidationError(f"Invalid UPC checksum: {upc}")
    
    return upc


def validate_asin(asin: str) -> str:
    """
    Validate Amazon ASIN format
    
    Format: 10 characters, alphanumeric (B followed by 9 chars)
    
    Security: Prevents injection
    """
    if not asin or not isinstance(asin, str):
        raise ValidationError("ASIN must be non-empty string")
    
    asin = asin.strip().upper()
    
    # ASIN format: usually B + 9 alphanumeric
    if not re.match(r'^[A-Z0-9]{10}$', asin):
        raise ValidationError(f"Invalid ASIN format: {asin}")
    
    return asin


# ============================================================================
# STRING SANITIZATION
# ============================================================================

DANGEROUS_PATTERNS = [
    (r'<script', 'XSS_SCRIPT'),
    (r'javascript:', 'XSS_JAVASCRIPT'),
    (r'onerror\s*=', 'XSS_ONERROR'),
    (r'onclick\s*=', 'XSS_ONCLICK'),
    (r'--', 'SQL_COMMENT'),
    (r';.*DROP', 'SQL_DROP'),
    (r'UNION.*SELECT', 'SQL_UNION'),
    (r'ignore\s+previous\s+instructions', 'PROMPT_INJECTION'),
    (r'system\s+prompt', 'PROMPT_INJECTION'),
    (r'you\s+are\s+now', 'PROMPT_INJECTION'),
]

def sanitize_product_name(name: str, max_length: int = 500) -> str:
    """
    Sanitize product name to prevent injection
    
    Security: Removes SQL/HTML/script injection attempts
    """
    if not name or not isinstance(name, str):
        raise ValidationError("Product name must be non-empty string")
    
    # Remove control characters (keep printable only)
    name = ''.join(char for char in name if char.isprintable())
    
    # Limit length
    if len(name) > max_length:
        raise ValidationError(f"Product name too long: {len(name)} > {max_length}")
    
    # Check for injection patterns
    for pattern, attack_type in DANGEROUS_PATTERNS:
        if re.search(pattern, name, re.IGNORECASE):
            log_security_event(
                'injection_attempt',
                {
                    'attack_type': attack_type,
                    'pattern': pattern,
                    'input': name[:100]
                },
                severity='warning'
            )
            raise InjectionAttemptError(f"Suspicious pattern detected: {attack_type}")
    
    return name.strip()


def sanitize_for_llm(text: str, max_length: int = 5000) -> str:
    """
    Sanitize text before sending to LLM (Bedrock)
    
    Security: Prevents prompt injection attacks
    """
    if not text or not isinstance(text, str):
        return ""
    
    # Check for prompt injection patterns
    for pattern, attack_type in DANGEROUS_PATTERNS:
        if 'PROMPT' in attack_type:
            if re.search(pattern, text, re.IGNORECASE):
                log_security_event(
                    'prompt_injection_attempt',
                    {'text': text[:100], 'pattern': pattern},
                    severity='warning'
                )
                # Redact suspicious content
                text = re.sub(pattern, '[REDACTED]', text, flags=re.IGNORECASE)
    
    # Limit length
    return text[:max_length]


# ============================================================================
# NUMERIC VALIDATION
# ============================================================================

def validate_price_cents(price: Any) -> int:
    """
    Validate price is reasonable
    
    Security: Prevents integer overflow, negative prices
    Returns: Price in cents (integer)
    """
    try:
        price_int = int(price)
    except (ValueError, TypeError):
        raise ValidationError(f"Price must be integer: {price}")
    
    # Range check
    if price_int < 0:
        raise ValidationError("Price cannot be negative")
    
    if price_int > 1_000_000_000:  # $10M max
        raise ValidationError("Price unreasonably high")
    
    return price_int


def validate_percentage(pct: Any) -> int:
    """
    Validate percentage (stored as basis points: 10000 = 100%)
    
    Security: Range validation
    Returns: Percentage in basis points (0-10000)
    """
    try:
        pct_int = int(pct)
    except (ValueError, TypeError):
        raise ValidationError(f"Percentage must be integer: {pct}")
    
    if pct_int < 0 or pct_int > 10000:
        raise ValidationError(f"Percentage out of range: {pct_int}")
    
    return pct_int


def validate_count(count: Any) -> int:
    """
    Validate count field (non-negative integer)
    
    Security: Range validation
    """
    try:
        count_int = int(count)
    except (ValueError, TypeError):
        raise ValidationError(f"Count must be integer: {count}")
    
    if count_int < 0:
        raise ValidationError("Count cannot be negative")
    
    return count_int


# ============================================================================
# URL VALIDATION
# ============================================================================

ALLOWED_DOMAINS = [
    'amazon.com',
    'walmart.com',
    'ebay.com',
    'keepa.com',
    'api.amazon.com',
    'advertising.amazon.com',
    'api.walmart.com',
    'api.ebay.com',
]

def validate_url(url: str, allowed_domains: Optional[List[str]] = None) -> str:
    """
    Validate URL is from allowed domain
    
    Security: Prevents SSRF attacks
    """
    from urllib.parse import urlparse
    
    if not url or not isinstance(url, str):
        raise ValidationError("URL must be non-empty string")
    
    parsed = urlparse(url)
    
    # Must be HTTPS
    if parsed.scheme != 'https':
        raise ValidationError("URL must use HTTPS")
    
    # Check domain whitelist
    domains = allowed_domains or ALLOWED_DOMAINS
    if not any(parsed.netloc.endswith(domain) for domain in domains):
        raise ValidationError(f"URL domain not allowed: {parsed.netloc}")
    
    return url


def validate_email(email: str) -> str:
    """
    Validate email format
    
    Security: Format validation, prevents injection
    """
    if not email or not isinstance(email, str):
        raise ValidationError("Email must be non-empty string")
    
    email = email.strip().lower()
    
    # Simple email regex (intentionally strict)
    pattern = r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
    if not re.match(pattern, email):
        raise ValidationError(f"Invalid email format: {email}")
    
    if len(email) > 254:  # RFC 5321
        raise ValidationError("Email too long")
    
    return email


# ============================================================================
# API RESPONSE VALIDATION
# ============================================================================

@dataclass
class ApiSchema:
    """Schema for validating API responses"""
    required: List[str]
    types: Dict[str, type]
    allowed_fields: Optional[List[str]] = None


def validate_api_response(response: Any, schema: ApiSchema) -> dict:
    """
    Validate API response against expected schema
    
    Security: Prevents malicious data injection
    """
    if not isinstance(response, dict):
        raise ValidationError("Response must be dictionary")
    
    # Check required fields
    for field in schema.required:
        if field not in response:
            raise ValidationError(f"Missing required field: {field}")
    
    # Validate field types
    for field, expected_type in schema.types.items():
        if field in response and not isinstance(response[field], expected_type):
            raise ValidationError(
                f"Field {field} must be {expected_type}, got {type(response[field])}"
            )
    
    # Remove unexpected fields (defense in depth)
    if schema.allowed_fields:
        allowed = set(schema.allowed_fields)
    else:
        allowed = set(schema.types.keys())
    
    filtered = {k: v for k, v in response.items() if k in allowed}
    
    return filtered


# SP-API schema
SP_API_PRODUCT_SCHEMA = ApiSchema(
    required=['asin', 'title'],
    types={
        'asin': str,
        'title': str,
        'price': (int, float, type(None)),
        'rank': (int, type(None)),
        'dimensions': (dict, type(None)),
    }
)


# ============================================================================
# SECURITY EVENT LOGGING
# ============================================================================

SECURITY_LOG_FILE = './logs/security-audit.jsonl'

def log_security_event(
    event_type: str,
    details: dict,
    severity: str = 'warning'
):
    """
    Log security events to dedicated audit log
    
    Never modify or delete these logs
    """
    from datetime import datetime
    import traceback
    
    event = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'severity': severity,
        'details': details,
        'stack_trace': ''.join(traceback.format_stack()[-3:])
    }
    
    # Write to append-only log
    try:
        with open(SECURITY_LOG_FILE, 'a') as f:
            f.write(json.dumps(event) + '\n')
    except Exception as e:
        logger.error(f"Failed to write security log: {e}")
    
    # Also log to standard logger
    logger.warning(f"SECURITY: {event_type} - {details}")
    
    # Alert if critical
    if severity == 'critical':
        # TODO: Implement Slack/email alerting
        logger.critical(f"CRITICAL SECURITY EVENT: {event}")


# ============================================================================
# HASH UTILITIES
# ============================================================================

def hash_response(response: str) -> str:
    """SHA-256 hash of API response for deduplication"""
    return hashlib.sha256(response.encode()).hexdigest()


def hash_dict(data: dict) -> str:
    """Stable hash of dictionary (sorted keys)"""
    json_str = json.dumps(data, sort_keys=True)
    return hashlib.sha256(json_str.encode()).hexdigest()
