# tools/edit_lore.py
from pydantic import BaseModel, Field
from typing import Any, Optional
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import add_lore_entry, get_lore_by_topic

class EditLoreArgs(BaseModel):
    topic: str = Field(..., description="The topic/name of the lore entry to edit")
    description: Optional[str] = Field(None, description="New description")
    era: Optional[str] = Field(None, description="New era")
    author: str = Field(default="user", description="Author of the edit")

def run(topic: str, description: Optional[str] = None, era: Optional[str] = None, author: str = "user") -> Any:
    """
    Edit an existing lore entry by updating its fields.
    """
    # Get existing entry
    existing = get_lore_by_topic(topic)
    if not existing:
        return {"error": f"No lore found for topic '{topic}'. Use add_event to create new entries."}
    
    # Merge updates with existing data
    updated_data = {**existing}
    if description:
        updated_data["description"] = description
    if era:
        updated_data["era"] = era
    
    # Save back to database
    result = add_lore_entry(topic, updated_data, author=author, canonical=True)
    
    return {
        "status": "updated",
        "topic": result["topic"],
        "changes": {
            "description": description if description else "unchanged",
            "era": era if era else "unchanged"
        },
        "entry": result["entry"]
    }
