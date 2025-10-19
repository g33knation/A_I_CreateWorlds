"""
2️⃣ Context Enrichment Pipeline Stage
"""
from typing import Dict, Any
from .base import PipelineStage
from datetime import datetime


class ContextEnrichmentPipeline(PipelineStage):
    """Enriches context with metadata, history, and environmental data"""
    
    def __init__(self):
        super().__init__("context_enrichment")
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add contextual information to the request
        """
        # Add timestamp
        context['timestamp'] = datetime.utcnow().isoformat() + 'Z'
        
        # Add model metadata
        if 'model' in context:
            context['model_metadata'] = {
                'name': context['model'],
                'provider': 'ollama',
                'selected_at': context['timestamp']
            }
        
        # Add user/session info
        context['session'] = {
            'user_agent': context.get('user_agent', 'unknown'),
            'request_id': context.get('request_id', 'no-id')
        }
        
        # Load chat history if available
        if context.get('chat_history'):
            context['history_length'] = len(context['chat_history'])
            self.logger.info(f"Loaded {context['history_length']} previous messages")
        
        # Add mode flags
        context['mode'] = {
            'creative': context.get('creative_mode', True),
            'strict': not context.get('creative_mode', True)
        }
        
        self.logger.info(f"Context enriched with metadata")
        return context
