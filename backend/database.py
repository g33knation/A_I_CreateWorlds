"""
SQLite database module for lore management
"""
import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from contextlib import contextmanager
import datetime

DB_PATH = Path(__file__).parent / "data" / "lore.db"


def init_db():
    """Initialize the database with required tables"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Main lore table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lore (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT UNIQUE NOT NULL,
            data TEXT NOT NULL,
            author TEXT DEFAULT 'anonymous',
            canonical BOOLEAN DEFAULT 0,
            category TEXT DEFAULT 'general',
            tags TEXT DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Full-text search virtual table
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS lore_fts USING fts5(
            topic,
            content,
            content=lore,
            content_rowid=id
        )
    """)
    
    # Triggers to keep FTS in sync
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS lore_ai AFTER INSERT ON lore BEGIN
            INSERT INTO lore_fts(rowid, topic, content)
            VALUES (new.id, new.topic, new.data);
        END
    """)
    
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS lore_ad AFTER DELETE ON lore BEGIN
            INSERT INTO lore_fts(lore_fts, rowid, topic, content)
            VALUES('delete', old.id, old.topic, old.data);
        END
    """)
    
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS lore_au AFTER UPDATE ON lore BEGIN
            INSERT INTO lore_fts(lore_fts, rowid, topic, content)
            VALUES('delete', old.id, old.topic, old.data);
            INSERT INTO lore_fts(rowid, topic, content)
            VALUES (new.id, new.topic, new.data);
        END
    """)
    
    conn.commit()
    conn.close()
    print(f"✓ Database initialized at {DB_PATH}")


@contextmanager
def get_db():
    """Context manager for database connections"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_lore() -> Dict[str, Any]:
    """Get all lore entries as a dictionary"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT topic, data FROM lore ORDER BY created_at DESC")
        rows = cursor.fetchall()
        
        result = {}
        for row in rows:
            result[row['topic']] = json.loads(row['data'])
        
        return result


def get_lore_by_topic(topic: str) -> Optional[Dict[str, Any]]:
    """Get a specific lore entry by topic (case-insensitive)"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT data FROM lore WHERE topic COLLATE NOCASE = ?", (topic,))
        row = cursor.fetchone()
        
        if row:
            return json.loads(row['data'])
        return None


def search_lore(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Full-text search across lore entries"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Clean query for FTS5: escape special characters
        clean_query = query.replace('"', '').replace('?', '').replace('*', '').strip()
        
        # Try phrase search first
        fts_query = f'"{clean_query}"'
        
        # FTS5 search with ranking
        cursor.execute("""
            SELECT l.topic, l.data, 
                   bm25(lore_fts) as score
            FROM lore_fts
            JOIN lore l ON lore_fts.rowid = l.id
            WHERE lore_fts MATCH ?
            ORDER BY score
            LIMIT ?
        """, (fts_query, limit))
        
        rows = cursor.fetchall()
        
        # If no results with phrase search, try individual words with OR
        if not rows and ' ' in clean_query:
            words = clean_query.split()
            fts_query = ' OR '.join(words)
            cursor.execute("""
                SELECT l.topic, l.data, 
                       bm25(lore_fts) as score
                FROM lore_fts
                JOIN lore l ON lore_fts.rowid = l.id
                WHERE lore_fts MATCH ?
                ORDER BY score
                LIMIT ?
            """, (fts_query, limit))
            rows = cursor.fetchall()
        
        # If still no results, try without quotes (single word)
        if not rows:
            cursor.execute("""
                SELECT l.topic, l.data, 
                       bm25(lore_fts) as score
                FROM lore_fts
                JOIN lore l ON lore_fts.rowid = l.id
                WHERE lore_fts MATCH ?
                ORDER BY score
                LIMIT ?
            """, (clean_query, limit))
            rows = cursor.fetchall()
        
        results = []
        for row in rows:
            results.append({
                "topic": row['topic'],
                "score": abs(row['score']),  # BM25 scores are negative
                "entry": json.loads(row['data'])
            })
        
        return results


def add_lore_entry(topic: str, data: Dict[str, Any], author: str = "anonymous", canonical: bool = False) -> Dict[str, Any]:
    """Add or update a lore entry"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Check if topic exists
        cursor.execute("SELECT id FROM lore WHERE topic = ?", (topic,))
        existing = cursor.fetchone()
        
        data_json = json.dumps(data, ensure_ascii=False)
        
        if existing and not canonical:
            # Create a unique name by appending number
            idx = 1
            new_topic = f"{topic} ({idx})"
            while True:
                cursor.execute("SELECT id FROM lore WHERE topic = ?", (new_topic,))
                if not cursor.fetchone():
                    break
                idx += 1
                new_topic = f"{topic} ({idx})"
            topic = new_topic
        
        # Insert or replace
        cursor.execute("""
            INSERT OR REPLACE INTO lore (topic, data, author, canonical, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (topic, data_json, author, int(canonical)))
        
        return {
            "topic": topic,
            "entry": data,
            "author": author,
            "canonical": canonical
        }


def migrate_from_json():
    """Migrate existing lore.json data to SQLite"""
    json_path = Path(__file__).parent / "data" / "lore.json"
    
    if not json_path.exists():
        print("No lore.json found to migrate")
        return
    
    with open(json_path, 'r', encoding='utf-8') as f:
        lore_data = json.load(f)
    
    print(f"Migrating {len(lore_data)} entries from lore.json...")
    
    with get_db() as conn:
        cursor = conn.cursor()
        for topic, data in lore_data.items():
            data_json = json.dumps(data, ensure_ascii=False)
            cursor.execute("""
                INSERT OR IGNORE INTO lore (topic, data, author, canonical)
                VALUES (?, ?, ?, ?)
            """, (topic, data_json, "system", 1))
    
    print(f"✓ Migration complete!")


if __name__ == "__main__":
    # Initialize database and migrate
    init_db()
    migrate_from_json()
