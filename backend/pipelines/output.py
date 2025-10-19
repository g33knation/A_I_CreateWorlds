"""
6️⃣ Output Formatting Pipeline Stage
"""
from typing import Dict, Any
from .base import PipelineStage


class OutputPipeline(PipelineStage):
    """Formats final output for client consumption"""
    
    def __init__(self):
        super().__init__("output")
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build clean, structured response for frontend
        """
        # Build success response
        output = {
            'status': 'success' if not context.get('pipeline_failed') else 'error',
            'data': {
                'response': context.get('cleaned_response', ''),
                'model': context.get('model'),
                'timestamp': context.get('timestamp')
            },
            'metadata': {
                'metrics': context.get('pipeline_metrics', {}),
                'mode': context.get('mode', {}),
                'events_recorded': len(context.get('events_recorded', []))
            }
        }
        
        # Add tool calls if present
        if context.get('tool_calls'):
            output['data']['tool_calls'] = context['tool_calls']
        
        # Add validation info
        if not context.get('validation_passed'):
            output['status'] = 'error'
            output['error'] = {
                'type': 'validation_error',
                'details': context.get('validation_errors', [])
            }
        
        # Add inference errors (but sanitize stack traces)
        if context.get('inference_error'):
            output['status'] = 'error'
            output['error'] = {
                'type': 'inference_error',
                'message': context['inference_error']
            }
        
        # NEVER expose raw stack traces or internal errors to client
        context['final_output'] = output
        
        self.logger.info(f"Output formatted: {output['status']}")
        return context
