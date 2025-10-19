"""
Builder for chat pipeline - integrates all stages
"""
from pipelines.base import Pipeline
from pipelines.validation import ValidationPipeline
from pipelines.context import ContextEnrichmentPipeline
from pipelines.inference import InferencePipeline
from pipelines.transform import TransformationPipeline
from pipelines.storage import StoragePipeline
from pipelines.output import OutputPipeline


def build_chat_pipeline() -> Pipeline:
    """
    Build the full chat processing pipeline
    
    Returns:
        Configured Pipeline instance
    """
    pipeline = Pipeline("chat")
    
    # Add stages in order
    pipeline.add_stage(ValidationPipeline())
    pipeline.add_stage(ContextEnrichmentPipeline())
    pipeline.add_stage(InferencePipeline(max_retries=2, timeout=60))
    pipeline.add_stage(TransformationPipeline())
    pipeline.add_stage(StoragePipeline(log_dir="logs"))
    pipeline.add_stage(OutputPipeline())
    
    return pipeline


def build_tool_pipeline() -> Pipeline:
    """
    Build pipeline for tool execution
    
    Returns:
        Configured Pipeline instance
    """
    pipeline = Pipeline("tool")
    
    # Tools don't need inference, simpler pipeline
    pipeline.add_stage(ValidationPipeline())
    pipeline.add_stage(ContextEnrichmentPipeline())
    # Tool execution happens here (custom stage)
    pipeline.add_stage(StoragePipeline(log_dir="logs"))
    pipeline.add_stage(OutputPipeline())
    
    return pipeline
