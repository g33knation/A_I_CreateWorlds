"""
Enhanced Lore Manager Service
Wraps database.py with additional features like tags, categories, and summarization
"""
import json
from typing import List, Dict, Optional
from datetime import datetime
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from database import get_db, add_lore_entry, get_lore_by_topic, search_lore as db_search_lore


# ========== CONFIGURATION ==========
SUMMARY_LIMIT = 400  # max characters for summaries
CATEGORIES = ["characters", "events", "places", "items", "general"]


# ========== ENHANCED FUNCTIONS ==========

def save_lore(
    name: str,
    summary: str,
    category: str = "general",
    tags: List[str] = None,
    era: str = "Unknown",
    author: str = "user",
    canonical: bool = False,
    **extra_fields
) -> str:
    """
    Save a lore entry with category and tags support
    
    Args:
        name: Entry name/topic
        summary: Description text
        category: One of: characters, events, places, items, general
        tags: List of tags for searching
        era: Time period
        author: Who created this entry
        canonical: Is this official lore?
        **extra_fields: Any additional custom fields
        
    Returns:
        Entry ID/topic name
    """
    if category not in CATEGORIES:
        category = "general"
    
    tags = tags or []
    
    # Build entry data
    entry_data = {
        "description": summary,
        "era": era,
        "category": category,
        "tags": tags,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "canonical": canonical,
        **extra_fields
    }
    
    # Save to database
    result = add_lore_entry(name, entry_data, author=author, canonical=canonical)
    
    # Update category and tags in DB
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE lore SET category = ?, tags = ? WHERE topic = ?",
            (category, json.dumps(tags), name)
        )
        conn.commit()
    
    return result["topic"]


def load_lore(category: Optional[str] = None, tags: Optional[List[str]] = None) -> List[Dict]:
    """
    Load lore entries filtered by category and/or tags
    
    Args:
        category: Filter by category (characters, events, etc.)
        tags: Filter by tags (must match at least one)
        
    Returns:
        List of lore entries
    """
    with get_db() as conn:
        cursor = conn.cursor()
        
        query = "SELECT topic, data, category, tags, created_at FROM lore WHERE 1=1"
        params = []
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            entry = json.loads(row['data'])
            entry_tags = json.loads(row.get('tags', '[]'))
            
            # Filter by tags if specified
            if tags:
                if not any(tag in entry_tags for tag in tags):
                    continue
            
            results.append({
                'name': row['topic'],
                'summary': entry.get('description', ''),
                'category': row.get('category', 'general'),
                'tags': entry_tags,
                'era': entry.get('era', 'Unknown'),
                'timestamp': row.get('created_at', ''),
                'full_data': entry
            })
        
        return results


def search_lore(
    query: str,
    category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    max_results: int = 5
) -> List[Dict]:
    """
    Enhanced search with category and tag filtering
    
    Args:
        query: Search query text
        category: Filter by category
        tags: Filter by tags
        max_results: Maximum results to return
        
    Returns:
        List of matching entries
    """
    # Use database FTS5 search
    raw_results = db_search_lore(query, limit=max_results * 2)  # Get extra for filtering
    
    # Filter by category/tags
    filtered = []
    for result in raw_results:
        entry_data = result['entry']
        
        # Load tags and category from database
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT category, tags FROM lore WHERE topic = ?",
                (result['topic'],)
            )
            row = cursor.fetchone()
            if row:
                entry_category = row['category'] or 'general'
                entry_tags = json.loads(row['tags'] or '[]')
            else:
                entry_category = 'general'
                entry_tags = []
        
        # Apply filters
        if category and entry_category != category:
            continue
        
        if tags and not any(tag in entry_tags for tag in tags):
            continue
        
        filtered.append({
            'name': result['topic'],
            'summary': entry_data.get('description', ''),
            'category': entry_category,
            'tags': entry_tags,
            'score': result['score'],
            'full_data': entry_data
        })
        
        if len(filtered) >= max_results:
            break
    
    return filtered


def summarize_text(text: str, max_length: int = SUMMARY_LIMIT) -> str:
    """
    Generate a concise summary by truncating at sentence boundary
    
    Args:
        text: Full text to summarize
        max_length: Maximum character length
        
    Returns:
        Truncated summary
    """
    if len(text) <= max_length:
        return text
    
    # Truncate at last sentence boundary
    truncated = text[:max_length]
    last_period = truncated.rfind('.')
    last_exclamation = truncated.rfind('!')
    last_question = truncated.rfind('?')
    
    last_sentence_end = max(last_period, last_exclamation, last_question)
    
    if last_sentence_end > 0:
        return truncated[:last_sentence_end + 1]
    else:
        return truncated.rsplit(' ', 1)[0] + "..."


def get_context_snippets(
    query: str,
    max_results: int = 3,
    category: Optional[str] = None,
    include_tags: bool = True
) -> str:
    """
    Retrieve formatted context snippets for LLM prompt injection
    
    Args:
        query: User query or context to search for
        max_results: Number of snippets to include
        category: Optionally filter by category
        include_tags: Whether to include tags in output
        
    Returns:
        Formatted context string ready for prompt injection
    """
    results = search_lore(query, category=category, max_results=max_results)
    
    if not results:
        return "No lore context found."
    
    snippets = []
    for r in results:
        summary = summarize_text(r.get('summary', ''), max_length=200)
        tag_str = f" [Tags: {', '.join(r.get('tags', []))}]" if include_tags and r.get('tags') else ""
        snippet = f"- {r.get('name', 'Unknown')}: {summary}{tag_str}"
        snippets.append(snippet)
    
    return "\n".join(snippets)


def add_tags(topic: str, new_tags: List[str]) -> bool:
    """Add tags to an existing entry"""
    entry = get_lore_by_topic(topic)
    if not entry:
        return False
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT tags FROM lore WHERE topic = ?", (topic,))
        row = cursor.fetchone()
        
        if row:
            existing_tags = json.loads(row['tags'] or '[]')
            combined_tags = list(set(existing_tags + new_tags))
            
            cursor.execute(
                "UPDATE lore SET tags = ? WHERE topic = ?",
                (json.dumps(combined_tags), topic)
            )
            conn.commit()
            return True
    
    return False


def set_category(topic: str, category: str) -> bool:
    """Set the category for an existing entry"""
    if category not in CATEGORIES:
        return False
    
    entry = get_lore_by_topic(topic)
    if not entry:
        return False
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE lore SET category = ? WHERE topic = ?",
            (category, topic)
        )
        conn.commit()
        return True


# ========== USAGE EXAMPLES ==========

if __name__ == "__main__":
    # Example: Save a character
    save_lore(
        name="Elandra the Silver Witch",
        summary="A reclusive witch bound to the northern storms, keeper of ancient prophecies",
        category="characters",
        tags=["witch", "frost", "seer", "magic"],
        era="Age of Twilight"
    )
    
    # Example: Search for witch-related lore
    results = search_lore("witch", category="characters")
    print(f"Found {len(results)} witch characters")
    
    # Example: Get context snippets for prompt
    context = get_context_snippets("Elandra prophecy", max_results=3)
    print(f"\nContext for AI:\n{context}")
