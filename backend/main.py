# main.py
import os
import importlib
import pkgutil
import json
from typing import Dict, Any
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from pathlib import Path
from security import verify_api_key
from database import init_db, migrate_from_json
from services.logger import setup_logging

# Config (env)
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
API_KEY = os.environ.get("STORY_MCP_API_KEY", "changeme")
TOOLS_PACKAGE = "tools"
TOOLS_PATH = Path(__file__).parent / "tools"
DATA_PATH = Path(__file__).parent / "data" / "lore.json"

app = FastAPI(title="Story MCP Server")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    print("🚀 Initializing Story MCP Server...")
    
    # Setup logging
    setup_logging(log_level="INFO", log_file="logs/server.log")
    
    # Initialize database
    init_db()
    
    # Migrate existing JSON data if present
    try:
        migrate_from_json()
    except Exception as e:
        print(f"Migration skipped: {e}")
    
    print("✓ Database ready")
    print("✓ Pipeline system loaded")
    
    # Register v2 endpoints
    try:
        from endpoints.chat_v2 import router as chat_v2_router
        app.include_router(chat_v2_router, tags=["chat_v2"])
        print("✓ Chat v2 endpoint registered")
    except Exception as e:
        print(f"⚠ Chat v2 endpoint not available: {e}")

# CORS — set allowed origins via env var or default localhost
origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dynamic tool discovery
def discover_tools() -> Dict[str, Dict[str, Any]]:
    tools = {}
    for finder, name, ispkg in pkgutil.iter_modules([str(TOOLS_PATH)]):
        try:
            mod = importlib.import_module(f"{TOOLS_PACKAGE}.{name}")
            # introspect advertised args by reading a pydantic class if present
            args = {}
            if hasattr(mod, "GetLoreArgs"):
                args = {k: str(v) for k, v in mod.GetLoreArgs.__fields__.items()}
            elif hasattr(mod, "AddEventArgs"):
                args = {k: str(v) for k, v in mod.AddEventArgs.__fields__.items()}
            elif hasattr(mod, "SearchArgs"):
                args = {k: str(v) for k, v in mod.SearchArgs.__fields__.items()}
            # generic: we can't force each tool to have the same signature; describe minimally
            tools[name] = {
                "module": name,
                "description": getattr(mod, "__doc__", "") or f"Tool module {name}",
                "args_hint": args
            }
        except Exception as e:
            tools[name] = {"module": name, "error": str(e)}
    return tools

@app.get("/tools")
async def list_tools():
    return discover_tools()

@app.get("/models")
async def list_models():
    """
    Query local Ollama daemon for available models.
    """
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=3)
        r.raise_for_status()
        models = r.json()
        return {"models": models}
    except Exception as e:
        # fallback: local file or empty
        return {"error": "Could not reach Ollama", "detail": str(e)}

class CallRequest(BaseModel):
    args: dict = {}

@app.post("/call/{tool_name}")
async def call_tool(
    request: Request, 
    tool_name: str, 
    payload: CallRequest
):
    """
    Validates input minimally and calls tools.<tool_name>.run(**args)
    """
    # ensure tool exists
    try:
        mod = importlib.import_module(f"{TOOLS_PACKAGE}.{tool_name}")
    except ModuleNotFoundError:
        raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")

    # Safe execution: only call run with explicit kwargs.
    args = payload.args or {}
    # Optionally: validate args using tool-specific pydantic class if present
    if hasattr(mod, "AddEventArgs"):
        # example of validating for add_event
        try:
            validated = mod.AddEventArgs(**args)
            args = validated.dict()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid args for {tool_name}: {exc}")
    elif hasattr(mod, "GetLoreArgs"):
        try:
            validated = mod.GetLoreArgs(**args)
            args = validated.dict()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid args for {tool_name}: {exc}")
    elif hasattr(mod, "SearchArgs"):
        try:
            validated = mod.SearchArgs(**args)
            args = validated.dict()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid args for {tool_name}: {exc}")
    elif hasattr(mod, "EditLoreArgs"):
        try:
            validated = mod.EditLoreArgs(**args)
            args = validated.dict()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid args for {tool_name}: {exc}")
    elif hasattr(mod, "DeleteLoreArgs"):
        try:
            validated = mod.DeleteLoreArgs(**args)
            args = validated.dict()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid args for {tool_name}: {exc}")

    try:
        result = mod.run(**args)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.post("/tts")
async def tts_endpoint(request: Request):
    """
    Text-to-speech endpoint.
    Uses Coqui TTS to synthesize audio and returns 'audio/wav' stream.
    """
    body = await request.json()
    text = body.get("text")
    speaker = body.get("speaker", "p225")  # Default speaker for multi-speaker models
    if not text:
        raise HTTPException(status_code=400, detail="Missing 'text' in payload")
    # Lazy import to avoid hard dependency if not used
    try:
        from TTS.api import TTS
    except Exception as e:
        raise HTTPException(status_code=500, detail="TTS backend not available. Install coqui-tts.") from e

    # instantiate model (cache in production)
    tts_model_name = os.environ.get("TTS_MODEL", "tts_models/en/vctk/vits")
    tts = TTS(tts_model_name, progress_bar=False, gpu=False)
    
    # Check if model supports multi-speaker
    if tts.is_multi_speaker:
        wav = tts.tts(text, speaker=speaker)
    else:
        wav = tts.tts(text)
    
    # return as wav bytes
    import io, soundfile as sf, numpy as np
    buf = io.BytesIO()
    sf.write(buf, np.array(wav), samplerate=tts.synthesizer.output_sample_rate, format="WAV")
    buf.seek(0)
    return StreamingResponse(buf, media_type="audio/wav")

@app.get("/tts/speakers")
async def get_tts_speakers():
    """
    Get available TTS speakers for multi-speaker models.
    """
    try:
        from TTS.api import TTS
        tts_model_name = os.environ.get("TTS_MODEL", "tts_models/en/vctk/vits")
        tts = TTS(tts_model_name, progress_bar=False, gpu=False)
        
        if tts.is_multi_speaker:
            speakers = tts.speakers if hasattr(tts, 'speakers') else []
            return {"speakers": speakers, "default": "p225"}
        else:
            return {"speakers": [], "default": None}
    except Exception as e:
        return {"speakers": [], "default": None, "error": str(e)}

@app.post("/chat")
async def chat_endpoint(request: Request):
    """
    Interactive chat/roleplay endpoint with tool calling.
    The AI can search lore for context and create events.
    Supports creative_mode toggle for worldbuilding vs strict accuracy.
    """
    from chat import process_chat_message
    
    body = await request.json()
    message = body.get("message")
    history = body.get("history", [])
    model = body.get("model", "llama3.2:latest")
    creative_mode = body.get("creative_mode", True)  # Default to creative
    
    if not message:
        raise HTTPException(status_code=400, detail="Missing 'message' in payload")
    
    result = process_chat_message(
        message, 
        chat_history=history, 
        ollama_model=model,
        creative_mode=creative_mode
    )
    return JSONResponse(content=result)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
