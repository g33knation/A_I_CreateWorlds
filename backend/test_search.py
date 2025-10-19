#!/usr/bin/env python3
"""Test FTS5 search with various queries"""

from database import search_lore

test_queries = [
    "Crystal Lake",
    "Tell me about Crystal Lake",
    "What is the plague?",
    "lake",
    "dragon",
    "test?with?special?chars",
    "test with spaces"
]

print("Testing FTS5 search queries...\n")
for query in test_queries:
    print(f"Query: {repr(query)}")
    try:
        results = search_lore(query, limit=2)
        if results:
            print(f"  ✓ Found {len(results)} results:")
            for r in results:
                print(f"    - {r['topic']} (score: {r['score']:.2f})")
        else:
            print("  ✓ No results (but no error)")
    except Exception as e:
        print(f"  ✗ Error: {e}")
    print()
