# tools/add_lore_with_tags.py
from pydantic import BaseModel, Field
from typing import Any, List, Optional
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from services.lore_manager import save_lore, CATEGORIES

class AddLoreWithTagsArgs(BaseModel):
    name: str = Field(..., description="Name/topic of the lore entry")
    summary: str = Field(..., description="Description or summary text")
    category: str = Field(default="general", description=f"Category: {', '.join(CATEGORIES)}")
    tags: List[str] = Field(default=[], description="Tags for searching (e.g. ['witch', 'frost', 'magic'])")
    era: str = Field(default="Unknown", description="Time period or era")
    author: str = Field(default="user", description="Author of this entry")
    canonical: bool = Field(default=False, description="Is this official canon lore?")

def run(
    name: str,
    summary: str,
    category: str = "general",
    tags: List[str] = None,
    era: str = "Unknown",
    author: str = "user",
    canonical: bool = False
) -> Any:
    """
    Add a lore entry with category and tags support
    
    Categories: characters, events, places, items, general
    Tags: List of keywords for searching
    """
    tags = tags or []
    
    try:
        topic_name = save_lore(
            name=name,
            summary=summary,
            category=category,
            tags=tags,
            era=era,
            author=author,
            canonical=canonical
        )
        
        return {
            "status": "created",
            "topic": topic_name,
            "category": category,
            "tags": tags,
            "era": era,
            "message": f"Successfully added {name} to {category} category with {len(tags)} tags"
        }
    except Exception as e:
        return {"error": str(e)}
