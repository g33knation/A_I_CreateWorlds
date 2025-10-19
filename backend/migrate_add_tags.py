#!/usr/bin/env python3
"""
Migration script to add category and tags columns to existing databases
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "lore.db"


def migrate():
    """Add category and tags columns if they don't exist"""
    if not DB_PATH.exists():
        print("No database found - will be created with new schema on first run")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if columns exist
    cursor.execute("PRAGMA table_info(lore)")
    columns = [row[1] for row in cursor.fetchall()]
    
    added = []
    
    # Add category column if missing
    if 'category' not in columns:
        cursor.execute("ALTER TABLE lore ADD COLUMN category TEXT DEFAULT 'general'")
        added.append('category')
    
    # Add tags column if missing
    if 'tags' not in columns:
        cursor.execute("ALTER TABLE lore ADD COLUMN tags TEXT DEFAULT '[]'")
        added.append('tags')
    
    conn.commit()
    conn.close()
    
    if added:
        print(f"✅ Migration complete! Added columns: {', '.join(added)}")
    else:
        print("✅ Database already up to date")


if __name__ == "__main__":
    migrate()
