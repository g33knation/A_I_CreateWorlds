# tools/delete_lore.py
from pydantic import BaseModel, Field
from typing import Any
import sys
from pathlib import Path

# Add parent directory to path to import database module
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import get_db

class DeleteLoreArgs(BaseModel):
    topic: str = Field(..., description="The topic/name of the lore entry to delete")

def run(topic: str) -> Any:
    """
    Delete a lore entry from the database.
    """
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Check if it exists
        cursor.execute("SELECT id FROM lore WHERE topic = ?", (topic,))
        row = cursor.fetchone()
        
        if not row:
            return {"error": f"No lore found for topic '{topic}'"}
        
        lore_id = row['id']
        
        # Delete from main table (FTS will cascade)
        cursor.execute("DELETE FROM lore WHERE id = ?", (lore_id,))
        conn.commit()
        
        return {
            "status": "deleted",
            "topic": topic,
            "message": f"Removed '{topic}' from the archives"
        }
