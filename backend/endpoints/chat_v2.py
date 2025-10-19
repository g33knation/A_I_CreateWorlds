"""
Chat endpoint using the new pipeline architecture
"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.chat_pipeline_builder import build_chat_pipeline
from database import search_lore

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, str]]] = []
    model: Optional[str] = "llama3.2:latest"
    creative_mode: Optional[bool] = True


@router.post("/v2/chat")
async def chat_v2(request: ChatRequest):
    """
    Enhanced chat endpoint using pipeline architecture
    
    Features:
    - Automatic validation
    - Context enrichment
    - Retry logic
    - Structured logging
    - Metric tracking
    """
    # Search for relevant lore
    search_results = []
    try:
        if request.message:
            search_results = search_lore(request.message, limit=3)
    except Exception as e:
        print(f"Search error: {e}")
    
    # Build archives context
    archives_context = ""
    if search_results:
        archives_context = "\n\n=== ARCHIVES DATABASE - READ WORD-FOR-WORD ===\n"
        for idx, res in enumerate(search_results, 1):
            archives_context += f"\n--- RECORD {idx} ---\n"
            archives_context += f"RECORD TITLE: {res['topic']}\n"
            archives_context += f"FULL TEXT:\n\"\"\"\n{res['entry'].get('description', 'N/A')}\n\"\"\"\n"
            archives_context += f"ERA: {res['entry'].get('era', 'Unknown')}\n"
        archives_context += "\n=== END OF ARCHIVES ===\n"
        archives_context += "\nIMPORTANT: Character names in the text MUST NOT be changed or substituted.\n"
    
    # Build messages for inference
    from chat import CREATIVE_PROMPT, STRICT_PROMPT
    base_prompt = CREATIVE_PROMPT if request.creative_mode else STRICT_PROMPT
    
    messages = [{"role": "system", "content": base_prompt}]
    messages.extend(request.history)
    
    # In strict mode, inject archives into user message
    if not request.creative_mode and search_results:
        enhanced_message = f"""{archives_context}

USER QUESTION: {request.message}

INSTRUCTIONS:
1. Read the archives WORD-FOR-WORD
2. ONLY answer what is specifically asked - do NOT add extra information about other people
3. DO NOT change character names (if text says "Uisdean", say "Uisdean" not "Aedulf")
4. DO NOT attribute one person's traits to another person
5. If the archives don't answer the question, say "The archives contain no information about [question]"
6. Quote EXACTLY what is written"""
        messages.append({"role": "user", "content": enhanced_message})
    else:
        if archives_context:
            messages.append({"role": "system", "content": archives_context})
        messages.append({"role": "user", "content": request.message})
    
    # Build pipeline
    pipeline = build_chat_pipeline()
    
    # Set temperature based on mode
    temperature = 0.9 if request.creative_mode else 0.0
    top_p = 0.95 if request.creative_mode else 0.1
    
    # Run pipeline
    try:
        result = pipeline.run({
            'message': request.message,
            'messages': messages,
            'chat_history': request.history,
            'model': request.model,
            'creative_mode': request.creative_mode,
            'temperature': temperature,
            'top_p': top_p,
            'search_results': search_results,
            'tool_calls': [{'tool': 'search_lore', 'args': {'query': request.message}, 'result': search_results}] if search_results else []
        })
        
        # Return formatted output
        return result.get('final_output', {'status': 'error', 'error': 'Pipeline failed'})
        
    except Exception as e:
        print(f"Pipeline error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
