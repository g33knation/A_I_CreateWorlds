#!/usr/bin/env python3
"""Test script to verify database queries work"""

from database import get_lore_by_topic, get_all_lore

print("=== Testing get_all_lore ===")
all_lore = get_all_lore()
print(f"Available topics: {list(all_lore.keys())}")

print("\n=== Testing get_lore_by_topic ===")
test_topics = ["Crystal Lake", "crystal lake", "Great Plague of Verathia"]

for topic in test_topics:
    print(f"\nQuerying: {repr(topic)}")
    result = get_lore_by_topic(topic)
    if result:
        print(f"✓ Found: {result.get('description', result.get('summary', 'N/A'))[:100]}...")
    else:
        print(f"✗ Not found")
