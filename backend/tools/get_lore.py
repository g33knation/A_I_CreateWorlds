# tools/get_lore.py
from pydantic import BaseModel
from typing import Optional, Any
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import get_all_lore, get_lore_by_topic, search_lore

class GetLoreArgs(BaseModel):
    topic: Optional[str] = None
    query: Optional[str] = None  # if present, do full-text search
    top_k: int = 5

def run(topic: Optional[str] = None, query: Optional[str] = None, top_k: int = 5) -> Any:
    """
    Returns exact lore by topic if provided, or best matches for a query using SQLite FTS.
    """
    print(f"[get_lore] Called with topic={repr(topic)}, query={repr(query)}, top_k={top_k}")
    
    if topic:
        print(f"[get_lore] Searching for topic: {repr(topic)}")
        result = get_lore_by_topic(topic)
        print(f"[get_lore] Result: {result}")
        if not result:
            return {"error": f"No lore found for topic '{topic}'."}
        return {"topic": topic, "entry": result}

    if query:
        # Use SQLite full-text search
        results = search_lore(query, limit=top_k)
        if not results:
            return {"query": query, "results": [], "note": "No matches found."}
        return {"query": query, "results": results}

    # no args: list available topics (brief)
    all_lore = get_all_lore()
    return {"topics": list(all_lore.keys()), "count": len(all_lore)}
