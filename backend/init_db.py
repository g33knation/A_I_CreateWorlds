#!/usr/bin/env python3
"""
Database initialization and migration script
Run this once to set up the SQLite database
"""
from database import init_db, migrate_from_json

if __name__ == "__main__":
    print("=" * 50)
    print("AI MAlive Database Setup")
    print("=" * 50)
    
    # Initialize the database
    init_db()
    
    # Migrate existing JSON data
    try:
        migrate_from_json()
    except Exception as e:
        print(f"⚠ Migration warning: {e}")
    
    print("\n✓ Database setup complete!")
    print("You can now start the server with: python main.py")
