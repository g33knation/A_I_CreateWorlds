# security.py
from fastapi import Header, HTTPException, Depends
from starlette.status import HTTP_401_UNAUTHORIZED
import os
from typing import Optional

API_KEY = os.environ.get("STORY_MCP_API_KEY", "changeme")  # override in production

def verify_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")):
    """
    FastAPI dependency for API key verification
    Use with Depends(verify_api_key) in route parameters
    
    NOTE: Currently disabled for local development with Ollama.
    To enable, add 'api_key: str = Depends(verify_api_key)' to route parameters.
    """
    if x_api_key is None:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED, 
            detail="X-API-Key header missing"
        )
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED, 
            detail="Invalid API key"
        )
    return x_api_key
