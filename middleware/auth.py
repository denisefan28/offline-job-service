"""
Authentication Middleware

Handles API token and Microsoft Bearer token authentication.
"""

import os
import logging
from functools import wraps
from datetime import datetime
from flask import request, jsonify

logger = logging.getLogger(__name__)

# Get API tokens from environment
API_TOKENS = []
for i in range(1, 6):  # Support up to 5 API tokens
    token = os.getenv(f'API_TOKEN_{i}')
    if token:
        API_TOKENS.append(token)

if not API_TOKENS:
    logger.warning("⚠ No API tokens configured! Set API_TOKEN_1 environment variable")

# Microsoft SSO Configuration
MS_TENANT_ID = os.getenv('MS_TENANT_ID')
MS_CLIENT_ID = os.getenv('MS_CLIENT_ID')


def require_auth(f):
    """
    Decorator for endpoint authentication.
    Checks API token or Microsoft user token.
    
    Usage:
        @app.route('/protected')
        @require_auth
        def protected_route():
            return "Authenticated!"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check API Token authentication
        api_token = request.headers.get('X-API-Token')
        if api_token and api_token in API_TOKENS:
            logger.debug(f"✓ Request authenticated via API token")
            request.auth_method = 'api_token'
            return f(*args, **kwargs)
        
        # Check Bearer token (Microsoft SSO)
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            
            if validate_microsoft_token(token):
                logger.debug(f"✓ Request authenticated via Bearer token")
                request.auth_method = 'bearer_token'
                return f(*args, **kwargs)
        
        # Authentication failed
        logger.warning(f"✗ Authentication failed for {request.method} {request.path}")
        return jsonify({
            "error": {
                "code": "INVALID_TOKEN",
                "message": "Authentication failed: Invalid or missing token",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 401
    
    return decorated_function


def validate_microsoft_token(token: str) -> bool:
    """
    Validate Microsoft Bearer token using MSAL.
    
    Args:
        token: The Bearer token to validate
    
    Returns:
        True if token is valid, False otherwise
    
    Note:
        This is a placeholder implementation. In production, you should:
        1. Decode the JWT token
        2. Verify signature using Microsoft's public keys
        3. Check token expiration
        4. Verify audience (aud) claim
        5. Verify issuer (iss) claim
        6. Check user's domain against allowed_domains
    """
    # TODO: Implement actual MSAL token validation
    # For development, accept any non-empty token
    if not MS_TENANT_ID or not MS_CLIENT_ID:
        logger.debug("Microsoft SSO not configured, rejecting bearer token")
        return False
    
    # In production, implement proper validation here
    # Example:
    # try:
    #     import jwt
    #     decoded = jwt.decode(
    #         token,
    #         options={"verify_signature": False}  # Verify in production!
    #     )
    #     
    #     # Check expiration
    #     if decoded['exp'] < datetime.utcnow().timestamp():
    #         return False
    #     
    #     # Check domain
    #     email = decoded.get('preferred_username')
    #     if not email or not email.endswith('@yourcompany.com'):
    #         return False
    #     
    #     return True
    # except Exception as e:
    #     logger.error(f"Token validation error: {e}")
    #     return False
    
    # For now, accept any non-empty token
    return len(token) > 0


def get_auth_info():
    """
    Get information about configured authentication methods.
    
    Returns:
        Dictionary with authentication configuration
    """
    return {
        "api_tokens_configured": len(API_TOKENS),
        "microsoft_sso_configured": bool(MS_TENANT_ID and MS_CLIENT_ID),
        "microsoft_tenant_id": MS_TENANT_ID if MS_TENANT_ID else "Not configured",
        "microsoft_client_id": MS_CLIENT_ID if MS_CLIENT_ID else "Not configured"
    }
