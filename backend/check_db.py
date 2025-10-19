import sqlite3
import json

conn = sqlite3.connect('data/lore.db')
cursor = conn.cursor()

print("\n=== ALL TOPICS IN DATABASE ===")
cursor.execute('SELECT topic FROM lore')
topics = [row[0] for row in cursor.fetchall()]
print(topics)

print("\n=== FULL LORE ENTRIES ===")
cursor.execute('SELECT topic, data FROM lore')
for row in cursor.fetchall():
    print(f"\nTopic: {row[0]}")
    print(f"Data: {row[1][:200]}...")

conn.close()
