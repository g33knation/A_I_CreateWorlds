"""
4️⃣ Validation & Transformation Pipeline Stage
"""
from typing import Dict, Any
import re
from .base import PipelineStage


class TransformationPipeline(PipelineStage):
    """Validates, sanitizes, and transforms AI output"""
    
    def __init__(self):
        super().__init__("transformation")
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse and clean AI response
        """
        ai_message = context.get('ai_message', '')
        
        # Sanitize output
        cleaned = self._sanitize_text(ai_message)
        context['cleaned_response'] = cleaned
        
        # Detect special markers (e.g., [RECORD_EVENT:...])
        markers = self._extract_markers(cleaned)
        if markers:
            context['detected_markers'] = markers
            self.logger.info(f"Found {len(markers)} special markers")
        
        # Basic hallucination detection (optional)
        if context.get('mode', {}).get('strict'):
            hallucination_score = self._detect_hallucinations(cleaned, context)
            context['hallucination_score'] = hallucination_score
            if hallucination_score > 0.7:
                self.logger.warning(f"High hallucination score: {hallucination_score}")
        
        return context
    
    def _sanitize_text(self, text: str) -> str:
        """Remove dangerous content and clean up text"""
        # Remove null bytes
        text = text.replace('\x00', '')
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def _extract_markers(self, text: str) -> list:
        """Extract special command markers like [RECORD_EVENT:...]"""
        markers = []
        pattern = r'\[RECORD_EVENT:\s*name="([^"]+)"\s*\|\s*description="([^"]+)"\s*\|\s*era="([^"]+)"\]'
        for match in re.finditer(pattern, text):
            markers.append({
                'type': 'RECORD_EVENT',
                'name': match.group(1),
                'description': match.group(2),
                'era': match.group(3)
            })
        return markers
    
    def _detect_hallucinations(self, text: str, context: Dict[str, Any]) -> float:
        """
        Simple hallucination detection based on context
        Returns score 0.0 (good) to 1.0 (likely hallucinating)
        """
        score = 0.0
        
        # Check for speculation phrases
        speculation_phrases = ['perhaps', 'likely', 'may have', 'might be', 'possibly']
        for phrase in speculation_phrases:
            if phrase in text.lower():
                score += 0.2
        
        # Check if mentioning things not in archives
        archives = context.get('search_results', [])
        if not archives and len(text) > 100:
            # Long response with no archive data is suspicious
            score += 0.3
        
        return min(score, 1.0)
