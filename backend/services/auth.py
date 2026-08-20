import hmac
import hashlib
import base64
import json
import time
from fastapi import Request, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from backend.config import settings, logger

# JWT native implementation using standard library
# Format: header.payload.signature

def base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

def base64url_decode(data: str) -> bytes:
    padding = '=' * (4 - len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)

def create_jwt_token(payload: dict, secret: str, expires_in: int = 3600) -> str:
    """
    Creates a secure signed HS256 JWT token using native hmac/hashlib.
    """
    header = {"alg": "HS256", "typ": "JWT"}
    payload_copy = payload.copy()
    payload_copy["exp"] = int(time.time()) + expires_in
    
    header_b64 = base64url_encode(json.dumps(header).encode('utf-8'))
    payload_b64 = base64url_encode(json.dumps(payload_copy).encode('utf-8'))
    
    signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
    signature = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    signature_b64 = base64url_encode(signature)
    
    return f"{header_b64}.{payload_b64}.{signature_b64}"

def verify_jwt_token(token: str, secret: str) -> dict:
    """
    Verifies the HS256 JWT token and returns the payload if valid.
    Raises ValueError on invalid signatures or expired tokens.
    """
    try:
        parts = token.split('.')
        if len(parts) != 3:
            raise ValueError("Invalid token format")
            
        header_b64, payload_b64, signature_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
        
        # Verify signature
        expected_sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
        expected_sig_b64 = base64url_encode(expected_sig)
        
        if not hmac.compare_digest(signature_b64, expected_sig_b64):
            raise ValueError("Invalid signature")
            
        # Decode and verify payload
        payload = json.loads(base64url_decode(payload_b64).decode('utf-8'))
        if payload.get("exp", 0) < time.time():
            raise ValueError("Token expired")
            
        return payload
    except Exception as e:
        raise ValueError(f"Token verification failed: {str(e)}")

# Secrets/credentials configuration
SECRET_KEY = settings.SECRET_KEY

# In-memory user store for demo SRE roles
USERS = {
    "admin": {"password_hash": hashlib.sha256("admin123".encode()).hexdigest(), "role": "admin"},
    "viewer": {"password_hash": hashlib.sha256("viewer123".encode()).hexdigest(), "role": "viewer"}
}

def verify_user(username: str, password_plain: str) -> dict | None:
    if username in USERS:
        hashed = hashlib.sha256(password_plain.encode()).hexdigest()
        if USERS[username]["password_hash"] == hashed:
            return {"username": username, "role": USERS[username]["role"]}
    return None

async def get_current_user(request: Request) -> dict:
    """
    Dependency checking the HTTP cookie or Authorization header.
    Redirects HTML views to login, raises 401 for REST APIs.
    """
    token = request.cookies.get("access_token")
    
    # Fallback to header
    auth_header = request.headers.get("Authorization")
    if not token and auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        
    is_html_req = "text/html" in request.headers.get("accept", "")
    
    if not token:
        if is_html_req:
            # Redirect to login page for browser sessions
            raise HTTPException(
                status_code=status.HTTP_307_TEMPORARY_REDIRECT,
                headers={"Location": "/login"}
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials missing."
        )
        
    try:
        payload = verify_jwt_token(token, SECRET_KEY)
        return payload
    except ValueError as e:
        logger.warning(f"Failed JWT verification: {str(e)}")
        if is_html_req:
            raise HTTPException(
                status_code=status.HTTP_307_TEMPORARY_REDIRECT,
                headers={"Location": "/login"}
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalid or expired. Please log in again."
        )

class RoleChecker:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles
        
    def __call__(self, user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. Insufficient administrative privileges."
            )
        return user
