"""
3️⃣ Inference Pipeline Stage
"""
from typing import Dict, Any
from .base import PipelineStage
import requests


class InferencePipeline(PipelineStage):
    """Handles LLM inference with retry logic"""
    
    def __init__(self, max_retries: int = 2, timeout: int = 60):
        super().__init__("inference")
        self.max_retries = max_retries
        self.timeout = timeout
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call LLM with structured prompt and retry on failure
        """
        # Build prompt/messages
        messages = context.get('messages', [])
        model = context.get('model', 'llama3.2:latest')
        temperature = context.get('temperature', 0.7)
        
        if not messages:
            raise ValueError("No messages provided for inference")
        
        # Try inference with retries
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                self.logger.info(f"Inference attempt {attempt + 1}/{self.max_retries + 1}")
                
                response = requests.post(
                    "http://localhost:11434/api/chat",
                    json={
                        "model": model,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "top_p": context.get('top_p', 0.9),
                            "repeat_penalty": context.get('repeat_penalty', 1.1)
                        }
                    },
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    context['inference_response'] = result
                    context['ai_message'] = result["message"]["content"]
                    context['inference_success'] = True
                    self.logger.info(f"Inference successful on attempt {attempt + 1}")
                    return context
                else:
                    last_error = f"HTTP {response.status_code}: {response.text}"
                    self.logger.warning(f"Inference failed: {last_error}")
                    
            except requests.Timeout:
                last_error = "Request timeout"
                self.logger.warning(f"Timeout on attempt {attempt + 1}")
            except Exception as e:
                last_error = str(e)
                self.logger.error(f"Error on attempt {attempt + 1}: {e}")
        
        # All retries failed
        context['inference_success'] = False
        context['inference_error'] = last_error
        raise RuntimeError(f"Inference failed after {self.max_retries + 1} attempts: {last_error}")
