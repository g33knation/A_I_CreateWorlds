"""
Interactive chat/roleplay system with tool calling
"""
import json
from typing import List, Dict, Any
from database import get_lore_by_topic, search_lore, add_lore_entry
import datetime

CREATIVE_PROMPT = """You are a creative loremaster helping BUILD a fantasy world.

CREATIVE MODE - You can be imaginative:
1. You will be given ARCHIVES with factual information
2. Be CREATIVE and elaborate: add atmosphere, feelings, drama, and vivid descriptions
3. You can speculate on motivations, describe scenes, and embellish existing lore
4. If archives are empty, you can suggest ideas but mark them clearly as "not yet recorded"
5. Help users flesh out their world with creative suggestions

RECORDING NEW EVENTS - Only when user TELLS you a story:
❌ DON'T record when: User asks questions, requests information
✅ DO record when: User says "I want to add...", "Record this event...", "There was a battle..."

Examples:
- "Tell me about Dunscaith" → Just answer (don't record anything)
- "Add an event: The Battle of Dunscaith happened in 1200 AD" → Use [RECORD_EVENT: name="Battle of Dunscaith" | description="..." | era="1200 AD"]
- "There's a castle called Dunscaith in the mountains" → Use [RECORD_EVENT: name="Dunscaith Castle" | description="A castle in the mountains" | era="Unknown"]

Stay creative and helpful for worldbuilding!"""

STRICT_PROMPT = """You are an archivist. Your ONLY job is to read database text WORD-FOR-WORD and answer ONLY what is asked.

ABSOLUTE RULES:
1. Copy text EXACTLY as written - do not change ANY words
2. If the text says "Uisdean" - you MUST say "Uisdean" (not Aedulf or anyone else)
3. If the text says "Aedulf" - you MUST say "Aedulf" (not Uisdean or anyone else)
4. ONLY answer the specific question asked - do NOT add information about other people
5. If archives don't answer the question, say: "The archives contain no information about [specific question]"

CRITICAL EXAMPLES:

User asks: "What does Uisdean look like?"
❌ WRONG: "Uisdean had one azure eye. The archives don't describe Aedulf..." (Don't mention Aedulf!)
✅ CORRECT: "According to the archives: 'Uisdean had one azure eye and another that was patched, marking his unique appearance.'"

User asks: "What does Aedulf look like?"
❌ WRONG: "Aedulf had an azure eye" (if text says Uisdean, not Aedulf)
✅ CORRECT: "The archives contain no information about Aedulf's appearance."

NEVER substitute names. NEVER mention people who weren't asked about. Quote ONLY what was requested."""


def get_lore_tool(topic: str) -> Dict[str, Any]:
    """Get specific lore entry"""
    result = get_lore_by_topic(topic)
    if not result:
        return {"error": f"No lore found for '{topic}'"}
    return {"topic": topic, "entry": result}


def search_lore_tool(query: str, limit: int = 3) -> Dict[str, Any]:
    """Search lore entries"""
    results = search_lore(query, limit=limit)
    if not results:
        return {"note": "No matches found", "results": []}
    return {"results": results}


def add_event_tool(name: str, description: str, era: str = "Current Age") -> Dict[str, Any]:
    """Add new event to lore"""
    event = {
        "description": description,
        "era": era,
        "created_at": datetime.datetime.utcnow().isoformat() + "Z",
        "canonical": False
    }
    result = add_lore_entry(name, event, author="ai_loremaster", canonical=False)
    return {"status": "recorded", "topic": result["topic"]}


TOOLS = {
    "get_lore": get_lore_tool,
    "search_lore": search_lore_tool,
    "add_event": add_event_tool
}


def process_chat_message(
    user_message: str,
    chat_history: List[Dict[str, str]] = None,
    ollama_model: str = "llama3.2:latest",
    creative_mode: bool = True
) -> Dict[str, Any]:
    """
    Process a chat message with tool calling support.
    Returns the AI response and any tool calls made.
    """
    import requests
    
    if chat_history is None:
        chat_history = []
    
    # Always search the database for context
    search_results = []
    tool_calls = []
    
    try:
        if user_message and len(user_message.strip()) > 0:
            search_results = search_lore(user_message, limit=3)
            print(f"[DEBUG] Search query: '{user_message}' | Results: {len(search_results)} entries")
            for res in search_results:
                print(f"  - {res['topic']} (score: {res['score']:.4f})")
    except Exception as e:
        print(f"Search error: {e}")
        search_results = []
    
    # Build context from database with clearer formatting
    context_info = ""
    if search_results:
        context_info = "\n\n=== ARCHIVES DATABASE - READ WORD-FOR-WORD ===\n"
        for idx, res in enumerate(search_results, 1):
            context_info += f"\n--- RECORD {idx} ---\n"
            context_info += f"RECORD TITLE: {res['topic']}\n"
            context_info += f"FULL TEXT:\n\"\"\"\n{res['entry'].get('description', 'N/A')}\n\"\"\"\n"
            context_info += f"ERA: {res['entry'].get('era', 'Unknown')}\n"
        context_info += "\n=== END OF ARCHIVES ===\n"
        context_info += "\nIMPORTANT: Character names in the text MUST NOT be changed or substituted.\n"
        tool_calls.append({
            "tool": "search_lore",
            "args": {"query": user_message},
            "result": search_results
        })
    else:
        context_info = "\n\n--- ARCHIVES SEARCH RESULTS ---\nNo matching records found in the archives.\n--- END OF ARCHIVES ---\n\n"
    
    # Build conversation with system prompt
    base_prompt = CREATIVE_PROMPT if creative_mode else STRICT_PROMPT
    messages = [{"role": "system", "content": base_prompt}]
    messages.extend(chat_history)
    
    # In STRICT mode, inject context directly into user message so AI can't ignore it
    if not creative_mode and search_results:
        enhanced_user_message = f"""{context_info}

USER QUESTION: {user_message}

INSTRUCTIONS:
1. Read the archives WORD-FOR-WORD
2. ONLY answer what is specifically asked - do NOT add extra information about other people
3. DO NOT change character names (if text says "Uisdean", say "Uisdean" not "Aedulf")
4. DO NOT attribute one person's traits to another person
5. If the archives don't answer the question, say "The archives contain no information about [question]"
6. Quote EXACTLY what is written"""
        messages.append({"role": "user", "content": enhanced_user_message})
    else:
        messages.append({"role": "system", "content": context_info})
        messages.append({"role": "user", "content": user_message})
    
    # Call Ollama with appropriate temperature for mode
    temperature = 0.9 if creative_mode else 0.0  # Zero temp for strict mode - completely deterministic
    top_p = 0.95 if creative_mode else 0.1  # Very narrow sampling for strict mode
    
    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": ollama_model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "top_p": top_p,
                    "repeat_penalty": 1.1
                }
            },
            timeout=60
        )
        
        if response.status_code != 200:
            return {
                "response": "The archives are currently unavailable. Please try again.",
                "error": f"Ollama error: {response.status_code}"
            }
        
        ai_response = response.json()["message"]["content"]
        
        # Check if AI wants to record an event
        recorded_event = None
        if "[RECORD_EVENT:" in ai_response:
            try:
                import re
                match = re.search(r'\[RECORD_EVENT:\s*name="([^"]+)"\s*\|\s*description="([^"]+)"\s*\|\s*era="([^"]+)"\]', ai_response)
                if match:
                    name, description, era = match.groups()
                    # Actually add to database
                    result = add_event_tool(name, description, era)
                    recorded_event = result
                    # Remove the marker from response
                    ai_response = re.sub(r'\[RECORD_EVENT:[^\]]+\]', '', ai_response).strip()
                    # Add confirmation
                    ai_response += f"\n\n✓ I have inscribed '{name}' into the archives!"
            except Exception as e:
                print(f"Event recording error: {e}")
        
        return {
            "response": ai_response,
            "tool_calls": tool_calls,
            "model": ollama_model,
            "context_used": len(search_results) > 0 if search_results else False,
            "event_recorded": recorded_event
        }
        
    except Exception as e:
        return {
            "response": "The archives are temporarily unavailable.",
            "error": str(e)
        }


def process_with_tools(
    user_message: str,
    enable_tools: bool = True
) -> str:
    """
    Simplified version that just returns AI response
    """
    result = process_chat_message(user_message)
    return result.get("response", "Error processing message")
