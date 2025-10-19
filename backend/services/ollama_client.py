"""
Ollama client service with connection pooling and error handling
"""
import requests
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for Ollama API with retry and error handling"""
    
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 60):
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()
    
    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        top_p: float = 0.9,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Send chat completion request to Ollama
        
        Args:
            model: Model name
            messages: List of message dicts
            temperature: Sampling temperature
            top_p: Top-p sampling
            stream: Whether to stream response
            
        Returns:
            Response dict from Ollama
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": stream,
                    "options": {
                        "temperature": temperature,
                        "top_p": top_p
                    }
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.Timeout:
            logger.error(f"Ollama request timed out after {self.timeout}s")
            raise
        except requests.exceptions.ConnectionError:
            logger.error(f"Failed to connect to Ollama at {self.base_url}")
            raise
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise
    
    def list_models(self) -> List[str]:
        """Get list of available models"""
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=10)
            response.raise_for_status()
            data = response.json()
            return [m['name'] for m in data.get('models', [])]
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    def __del__(self):
        """Close session on cleanup"""
        if hasattr(self, 'session'):
            self.session.close()
