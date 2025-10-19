"""
1️⃣ Input Validation Pipeline Stage
"""
from typing import Dict, Any
from pydantic import ValidationError
from .base import PipelineStage


class ValidationPipeline(PipelineStage):
    """Validates and sanitizes incoming requests"""
    
    def __init__(self):
        super().__init__("validation")
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate input data using Pydantic models
        """
        # Get the validator class if provided
        validator_class = context.get('validator')
        raw_args = context.get('args', {})
        
        if validator_class:
            try:
                # Validate with Pydantic
                validated = validator_class(**raw_args)
                context['validated_args'] = validated.dict()
                context['validation_passed'] = True
                self.logger.info(f"Validation passed: {list(raw_args.keys())}")
            except ValidationError as e:
                self.logger.error(f"Validation failed: {e}")
                context['validation_passed'] = False
                context['validation_errors'] = e.errors()
                raise ValueError(f"Input validation failed: {e}")
        else:
            # No validator, pass through
            context['validated_args'] = raw_args
            context['validation_passed'] = True
        
        # Sanitize strings (remove dangerous characters)
        context['validated_args'] = self._sanitize_dict(context['validated_args'])
        
        return context
    
    def _sanitize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove potentially dangerous characters from strings"""
        sanitized = {}
        for key, value in data.items():
            if isinstance(value, str):
                # Remove null bytes and other control characters
                sanitized[key] = value.replace('\x00', '').strip()
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_dict(value)
            else:
                sanitized[key] = value
        return sanitized
