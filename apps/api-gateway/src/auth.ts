/**
 * Cerebro OS Authentication & Authorization
 * 
 * Production-grade JWT authentication with tenant isolation,
 * API key management, and fine-grained access control.
 * 
 * Features:
 * - JWT token verification with RS256
 * - Multi-tenant isolation (tenant_id in all queries)
 * - API key authentication for service accounts
 * - Role-based access control (RBAC)
 * - Encrypted credential storage
 */

import { Context } from 'hono';
import type { Env } from './types';

// ========================================
// TYPE DEFINITIONS
// ========================================

export interface AuthContext {
  tenant_id: string;
  user_id: string;
  email?: string;
  role: 'admin' | 'user' | 'readonly' | 'service';
  permissions: string[];
  api_key_id?: string;
}

export interface JWTPayload {
  sub: string; // user_id
  tenant_id: string;
  email?: string;
  role: 'admin' | 'user' | 'readonly' | 'service';
  permissions?: string[];
  iat: number;
  exp: number;
}

export interface APIKey {
  key_id: string;
  tenant_id: string;
  key_hash: string;
  name: string;
  role: 'admin' | 'user' | 'readonly' | 'service';
  permissions: string;
  created_by: string;
  last_used_at: string | null;
  expires_at: string | null;
  is_active: number;
  created_at: string;
}

// ========================================
// JWT VERIFICATION
// ========================================

/**
 * Verify JWT token and extract claims
 * Uses Web Crypto API for RS256 verification
 */
export async function verifyJWT(token: string, env: Env): Promise<JWTPayload | null> {
  try {
    // Split JWT into parts
    const parts = token.split('.');
    if (parts.length !== 3) {
      return null;
    }

    const [headerB64, payloadB64, signatureB64] = parts;

    // Decode payload
    const payloadJson = atob(payloadB64.replace(/-/g, '+').replace(/_/g, '/'));
    const payload = JSON.parse(payloadJson) as JWTPayload;

    // Check expiration
    const now = Math.floor(Date.now() / 1000);
    if (payload.exp && payload.exp < now) {
      console.warn('[Auth] Token expired', { exp: payload.exp, now });
      return null;
    }

    // Verify signature with public key (from env)
    const publicKeyPEM = env.JWT_PUBLIC_KEY;
    if (!publicKeyPEM) {
      console.error('[Auth] JWT_PUBLIC_KEY not configured');
      return null;
    }

    const isValid = await verifySignature(
      `${headerB64}.${payloadB64}`,
      signatureB64,
      publicKeyPEM
    );

    if (!isValid) {
      console.warn('[Auth] Invalid JWT signature');
      return null;
    }

    return payload;
  } catch (error) {
    console.error('[Auth] JWT verification failed:', error);
    return null;
  }
}

/**
 * Verify JWT signature using RS256
 */
async function verifySignature(
  data: string,
  signature: string,
  publicKeyPEM: string
): Promise<boolean> {
  try {
    // Import public key
    const publicKey = await importPublicKey(publicKeyPEM);

    // Decode signature
    const signatureBytes = Uint8Array.from(
      atob(signature.replace(/-/g, '+').replace(/_/g, '/')),
      c => c.charCodeAt(0)
    );

    // Verify signature
    const dataBytes = new TextEncoder().encode(data);
    const isValid = await crypto.subtle.verify(
      {
        name: 'RSASSA-PKCS1-v1_5',
        hash: 'SHA-256',
      },
      publicKey,
      signatureBytes,
      dataBytes
    );

    return isValid;
  } catch (error) {
    console.error('[Auth] Signature verification error:', error);
    return false;
  }
}

/**
 * Import RSA public key from PEM format
 */
async function importPublicKey(pem: string): Promise<CryptoKey> {
  // Remove PEM header/footer and whitespace
  const pemContents = pem
    .replace(/-----BEGIN PUBLIC KEY-----/, '')
    .replace(/-----END PUBLIC KEY-----/, '')
    .replace(/\s/g, '');

  // Decode base64
  const binaryDer = atob(pemContents);
  const der = Uint8Array.from(binaryDer, c => c.charCodeAt(0));

  // Import key
  return await crypto.subtle.importKey(
    'spki',
    der,
    {
      name: 'RSASSA-PKCS1-v1_5',
      hash: 'SHA-256',
    },
    false,
    ['verify']
  );
}

// ========================================
// API KEY AUTHENTICATION
// ========================================

/**
 * Verify API key and return auth context
 */
export async function verifyAPIKey(
  apiKey: string,
  env: Env
): Promise<AuthContext | null> {
  try {
    // API keys have format: ck_live_KEYID_SECRET (similar to Stripe)
    const parts = apiKey.split('_');
    if (parts.length !== 4 || parts[0] !== 'ck') {
      return null;
    }

    const [prefix, mode, keyId, secret] = parts;

    // Hash the full API key for comparison
    const keyHash = await hashAPIKey(apiKey);

    // Look up key in database
    const key = await env.DB.prepare(
      `SELECT * FROM api_keys 
       WHERE key_id = ? AND key_hash = ? AND is_active = 1`
    )
      .bind(keyId, keyHash)
      .first<APIKey>();

    if (!key) {
      return null;
    }

    // Check expiration
    if (key.expires_at) {
      const expiresAt = new Date(key.expires_at).getTime();
      if (expiresAt < Date.now()) {
        console.warn('[Auth] API key expired', { key_id: keyId });
        return null;
      }
    }

    // Update last_used_at (async, don't await)
    env.DB.prepare('UPDATE api_keys SET last_used_at = CURRENT_TIMESTAMP WHERE key_id = ?')
      .bind(keyId)
      .run()
      .catch(err => console.error('[Auth] Failed to update last_used_at:', err));

    // Parse permissions
    const permissions = key.permissions ? JSON.parse(key.permissions) : [];

    return {
      tenant_id: key.tenant_id,
      user_id: `api_key:${keyId}`,
      role: key.role,
      permissions,
      api_key_id: keyId,
    };
  } catch (error) {
    console.error('[Auth] API key verification failed:', error);
    return null;
  }
}

/**
 * Hash API key using SHA-256
 */
async function hashAPIKey(apiKey: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(apiKey);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
  return hashHex;
}

/**
 * Generate new API key (returns unhashed key - save this!)
 */
export async function generateAPIKey(
  env: Env,
  tenantId: string,
  name: string,
  role: 'admin' | 'user' | 'readonly' | 'service',
  createdBy: string,
  permissions: string[] = [],
  expiresInDays?: number
): Promise<{ key: string; key_id: string }> {
  // Generate key components
  const keyId = generateRandomString(16);
  const secret = generateRandomString(32);
  const apiKey = `ck_live_${keyId}_${secret}`;

  // Hash the key
  const keyHash = await hashAPIKey(apiKey);

  // Calculate expiration
  let expiresAt: string | null = null;
  if (expiresInDays) {
    const expires = new Date();
    expires.setDate(expires.getDate() + expiresInDays);
    expiresAt = expires.toISOString();
  }

  // Store in database
  await env.DB.prepare(
    `INSERT INTO api_keys (
      key_id, tenant_id, key_hash, name, role, permissions,
      created_by, expires_at, is_active
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)`
  )
    .bind(
      keyId,
      tenantId,
      keyHash,
      name,
      role,
      JSON.stringify(permissions),
      createdBy,
      expiresAt
    )
    .run();

  return { key: apiKey, key_id: keyId };
}

/**
 * Revoke API key
 */
export async function revokeAPIKey(
  env: Env,
  tenantId: string,
  keyId: string
): Promise<boolean> {
  const result = await env.DB.prepare(
    'UPDATE api_keys SET is_active = 0 WHERE key_id = ? AND tenant_id = ?'
  )
    .bind(keyId, tenantId)
    .run();

  return result.success && (result.meta.changes ?? 0) > 0;
}

// ========================================
// AUTHENTICATION MIDDLEWARE
// ========================================

/**
 * Main authentication middleware for Hono
 * Extracts and verifies JWT or API key, injects auth context
 */
export async function authMiddleware(c: Context<{ Bindings: Env }>, next: () => Promise<void>) {
  const authHeader = c.req.header('Authorization');

  if (!authHeader) {
    return c.json({ success: false, error: 'Missing Authorization header' }, 401);
  }

  let authContext: AuthContext | null = null;

  // Check for Bearer token (JWT)
  if (authHeader.startsWith('Bearer ')) {
    const token = authHeader.substring(7);
    const payload = await verifyJWT(token, c.env);

    if (payload) {
      authContext = {
        tenant_id: payload.tenant_id,
        user_id: payload.sub,
        email: payload.email,
        role: payload.role,
        permissions: payload.permissions || [],
      };
    }
  }
  // Check for API key
  else if (authHeader.startsWith('ck_')) {
    authContext = await verifyAPIKey(authHeader, c.env);
  }

  if (!authContext) {
    return c.json({ success: false, error: 'Invalid or expired authentication' }, 401);
  }

  // Inject auth context into request
  c.set('auth', authContext);

  await next();
}

/**
 * Optional auth middleware - allows anonymous access but injects context if authenticated
 */
export async function optionalAuthMiddleware(
  c: Context<{ Bindings: Env }>,
  next: () => Promise<void>
) {
  const authHeader = c.req.header('Authorization');

  if (authHeader) {
    let authContext: AuthContext | null = null;

    if (authHeader.startsWith('Bearer ')) {
      const token = authHeader.substring(7);
      const payload = await verifyJWT(token, c.env);
      if (payload) {
        authContext = {
          tenant_id: payload.tenant_id,
          user_id: payload.sub,
          email: payload.email,
          role: payload.role,
          permissions: payload.permissions || [],
        };
      }
    } else if (authHeader.startsWith('ck_')) {
      authContext = await verifyAPIKey(authHeader, c.env);
    }

    if (authContext) {
      c.set('auth', authContext);
    }
  }

  await next();
}

/**
 * Role-based authorization middleware
 */
export function requireRole(...allowedRoles: Array<'admin' | 'user' | 'readonly' | 'service'>) {
  return async (c: Context<{ Bindings: Env }>, next: () => Promise<void>) => {
    const auth = c.get('auth') as AuthContext | undefined;

    if (!auth) {
      return c.json({ success: false, error: 'Authentication required' }, 401);
    }

    if (!allowedRoles.includes(auth.role)) {
      return c.json(
        { success: false, error: 'Insufficient permissions', required_role: allowedRoles },
        403
      );
    }

    await next();
  };
}

/**
 * Permission-based authorization middleware
 */
export function requirePermission(...requiredPermissions: string[]) {
  return async (c: Context<{ Bindings: Env }>, next: () => Promise<void>) => {
    const auth = c.get('auth') as AuthContext | undefined;

    if (!auth) {
      return c.json({ success: false, error: 'Authentication required' }, 401);
    }

    // Admin role has all permissions
    if (auth.role === 'admin') {
      await next();
      return;
    }

    // Check if user has required permissions
    const hasPermission = requiredPermissions.every(perm =>
      auth.permissions.includes(perm)
    );

    if (!hasPermission) {
      return c.json(
        {
          success: false,
          error: 'Insufficient permissions',
          required_permissions: requiredPermissions,
        },
        403
      );
    }

    await next();
  };
}

// ========================================
// HELPER FUNCTIONS
// ========================================

/**
 * Get authenticated context from request
 */
export function getAuth(c: Context): AuthContext {
  const auth = c.get('auth') as AuthContext | undefined;
  if (!auth) {
    throw new Error('Not authenticated - auth middleware not applied');
  }
  return auth;
}

/**
 * Generate cryptographically secure random string
 */
function generateRandomString(length: number): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  const randomValues = new Uint8Array(length);
  crypto.getRandomValues(randomValues);
  return Array.from(randomValues)
    .map(x => chars[x % chars.length])
    .join('');
}

// ========================================
// SP-API CREDENTIAL ENCRYPTION
// ========================================

/**
 * Encrypt SP-API credentials using AES-GCM
 */
export async function encryptCredentials(
  plaintext: string,
  encryptionKey: string
): Promise<{ encrypted: string; iv: string }> {
  const encoder = new TextEncoder();
  const data = encoder.encode(plaintext);

  // Derive encryption key from password
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    encoder.encode(encryptionKey),
    'PBKDF2',
    false,
    ['deriveBits', 'deriveKey']
  );

  const key = await crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: encoder.encode('cerebro-os-salt'), // In production, use random salt per tenant
      iterations: 100000,
      hash: 'SHA-256',
    },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );

  // Generate random IV
  const iv = crypto.getRandomValues(new Uint8Array(12));

  // Encrypt
  const encryptedBuffer = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    key,
    data
  );

  // Convert to base64
  const encrypted = btoa(String.fromCharCode(...new Uint8Array(encryptedBuffer)));
  const ivB64 = btoa(String.fromCharCode(...iv));

  return { encrypted, iv: ivB64 };
}

/**
 * Decrypt SP-API credentials using AES-GCM
 */
export async function decryptCredentials(
  encrypted: string,
  iv: string,
  encryptionKey: string
): Promise<string> {
  const encoder = new TextEncoder();

  // Derive encryption key
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    encoder.encode(encryptionKey),
    'PBKDF2',
    false,
    ['deriveBits', 'deriveKey']
  );

  const key = await crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: encoder.encode('cerebro-os-salt'),
      iterations: 100000,
      hash: 'SHA-256',
    },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );

  // Decode from base64
  const encryptedBytes = Uint8Array.from(atob(encrypted), c => c.charCodeAt(0));
  const ivBytes = Uint8Array.from(atob(iv), c => c.charCodeAt(0));

  // Decrypt
  const decryptedBuffer = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: ivBytes },
    key,
    encryptedBytes
  );

  // Convert to string
  const decoder = new TextDecoder();
  return decoder.decode(decryptedBuffer);
}
