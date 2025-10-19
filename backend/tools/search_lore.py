# tools/search_lore.py
"""
Full-text search using SQLite FTS5.
Searches across all lore entries and returns ranked results.
"""
from pydantic import BaseModel
from typing import Any
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import search_lore

class SearchArgs(BaseModel):
    query: str
    top_k: int = 5

def run(query: str, top_k: int = 5) -> Any:
    """
    Full-text search across lore entries using SQLite FTS5.
    Returns ranked results with BM25 scoring.
    """
    if not query:
        return {"error": "Query cannot be empty"}
    
    results = search_lore(query, limit=top_k)
    
    if not results:
        return {"query": query, "results": [], "note": "No matches found"}
    
    return {"query": query, "results": results, "count": len(results)}
