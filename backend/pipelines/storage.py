"""
5️⃣ Storage & Logging Pipeline Stage
"""
from typing import Dict, Any
from .base import PipelineStage
import json
from pathlib import Path
from datetime import datetime


class StoragePipeline(PipelineStage):
    """Handles data persistence and structured logging"""
    
    def __init__(self, log_dir: str = "logs"):
        super().__init__("storage")
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Save data to database and write structured logs
        """
        # Process any detected markers (e.g., RECORD_EVENT)
        markers = context.get('detected_markers', [])
        for marker in markers:
            if marker['type'] == 'RECORD_EVENT':
                self._record_event(marker, context)
        
        # Write structured log
        self._write_structured_log(context)
        
        # Track storage success
        context['storage_success'] = True
        
        return context
    
    def _record_event(self, marker: Dict[str, Any], context: Dict[str, Any]):
        """Record event to database"""
        try:
            from database import add_lore_entry
            
            event_data = {
                "description": marker['description'],
                "era": marker['era'],
                "created_at": context.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
                "canonical": False,
                "created_by_model": context.get('model', 'unknown')
            }
            
            result = add_lore_entry(
                marker['name'],
                event_data,
                author="ai_loremaster",
                canonical=False
            )
            
            self.logger.info(f"Recorded event: {marker['name']}")
            context.setdefault('events_recorded', []).append(result)
            
        except Exception as e:
            self.logger.error(f"Failed to record event: {e}")
    
    def _write_structured_log(self, context: Dict[str, Any]):
        """Write structured JSON log entry"""
        try:
            log_entry = {
                'timestamp': context.get('timestamp'),
                'request_id': context.get('session', {}).get('request_id'),
                'model': context.get('model'),
                'mode': context.get('mode'),
                'metrics': context.get('pipeline_metrics', {}),
                'inference_success': context.get('inference_success', False),
                'validation_passed': context.get('validation_passed', False),
                'error': context.get('pipeline_error')
            }
            
            # Write to daily log file
            log_file = self.log_dir / f"pipeline_{datetime.utcnow().strftime('%Y%m%d')}.jsonl"
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
                
        except Exception as e:
            self.logger.error(f"Failed to write log: {e}")
