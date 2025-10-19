# tools/add_event.py
from pydantic import BaseModel, Field
from typing import Any
import datetime
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import add_lore_entry

class AddEventArgs(BaseModel):
    name: str = Field(..., example="Festival of Cinders")
    description: str = Field(..., example="A midsummer festival where embers dance.")
    era: str = Field(..., example="Age of Prosperity")
    author: str = Field(default="anonymous", example="user123")
    canonical: bool = Field(default=False, description="If true, make event canonical immediately")

def run(name: str, description: str, era: str, author: str = "anonymous", canonical: bool = False) -> Any:
    """
    Append an event to the lore database using SQLite.
    In production, this should be gated by an approval workflow.
    """
    # create event object
    event = {
        "description": description,
        "era": era,
        "created_at": datetime.datetime.utcnow().isoformat() + "Z",
        "canonical": bool(canonical)
    }

    # Add to database (handles duplicates automatically)
    result = add_lore_entry(name, event, author=author, canonical=canonical)
    
    return {"status": "added", "topic": result["topic"], "entry": result["entry"]}
