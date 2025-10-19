"""
Base pipeline class for all processing stages
"""
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
import time
import logging

logger = logging.getLogger(__name__)


class PipelineStage(ABC):
    """Base class for all pipeline stages"""
    
    def __init__(self, stage_name: str):
        self.stage_name = stage_name
        self.logger = logging.getLogger(f"pipeline.{stage_name}")
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute this pipeline stage
        
        Args:
            context: Pipeline context dict containing all data
            
        Returns:
            Updated context dict
        """
        start_time = time.time()
        self.logger.info(f"[{self.stage_name}] Starting")
        
        try:
            result = self.process(context)
            
            elapsed = time.time() - start_time
            self.logger.info(f"[{self.stage_name}] Completed in {elapsed:.3f}s")
            
            # Track timing
            if 'pipeline_metrics' not in result:
                result['pipeline_metrics'] = {}
            result['pipeline_metrics'][self.stage_name] = elapsed
            
            return result
            
        except Exception as e:
            self.logger.error(f"[{self.stage_name}] Error: {e}", exc_info=True)
            context['pipeline_error'] = {
                'stage': self.stage_name,
                'error': str(e),
                'type': type(e).__name__
            }
            raise
    
    @abstractmethod
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Override this method with stage-specific logic"""
        pass


class Pipeline:
    """Orchestrates multiple pipeline stages"""
    
    def __init__(self, name: str):
        self.name = name
        self.stages: list[PipelineStage] = []
        self.logger = logging.getLogger(f"pipeline.{name}")
    
    def add_stage(self, stage: PipelineStage):
        """Add a processing stage to the pipeline"""
        self.stages.append(stage)
        return self
    
    def run(self, initial_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run all pipeline stages in sequence
        
        Args:
            initial_context: Initial data to process
            
        Returns:
            Final context after all stages
        """
        context = initial_context.copy()
        context['pipeline_name'] = self.name
        context['pipeline_metrics'] = {}
        
        self.logger.info(f"Starting pipeline: {self.name}")
        pipeline_start = time.time()
        
        for stage in self.stages:
            try:
                context = stage.execute(context)
            except Exception as e:
                self.logger.error(f"Pipeline failed at stage: {stage.stage_name}")
                context['pipeline_failed'] = True
                break
        
        total_time = time.time() - pipeline_start
        context['pipeline_metrics']['total'] = total_time
        
        self.logger.info(f"Pipeline completed in {total_time:.3f}s")
        return context
