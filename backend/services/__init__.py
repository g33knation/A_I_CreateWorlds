"""
Shared services for the MCP server
"""
from .ollama_client import OllamaClient
from .logger import setup_logging

__all__ = ['OllamaClient', 'setup_logging']
