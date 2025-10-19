"""
Tools module for AI MAlive MCP server

Each tool module exports:
- A Pydantic Args class for validation
- A run() function that executes the tool logic

Tools are dynamically loaded by main.py using importlib.
"""

# No exports needed - main.py imports modules dynamically
__all__ = []
