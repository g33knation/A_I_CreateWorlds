# 🏗️ Pipeline Architecture

## Overview

The Fantasy Lore MCP Server uses a modular pipeline architecture for processing all requests. Each request flows through multiple stages, allowing for clean separation of concerns, easy testing, and flexible configuration.

## Pipeline Flow

```
┌────────────────────────────┐
│        FRONTEND UI         │
│ (React + Tailwind + TTS)   │
└──────────────┬─────────────┘
               │
               ▼
┌──────────────────────────────────┐
│        API REQUEST (FastAPI)     │
└────────────────┬─────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│       1️⃣ VALIDATION PIPELINE                │
│  - Pydantic validation                       │
│  - Input sanitization                        │
│  - Type checking                             │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│    2️⃣ CONTEXT ENRICHMENT PIPELINE          │
│  - Add timestamps                            │
│  - Load chat history                         │
│  - Add model metadata                        │
│  - Session tracking                          │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│       3️⃣ INFERENCE PIPELINE                 │
│  - Build structured prompts                  │
│  - Call Ollama with retry logic              │
│  - Handle timeouts gracefully                │
│  - Temperature/sampling control              │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│    4️⃣ TRANSFORMATION PIPELINE               │
│  - Parse AI response                         │
│  - Sanitize output                           │
│  - Extract markers ([RECORD_EVENT:...])      │
│  - Hallucination detection (strict mode)     │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│       5️⃣ STORAGE PIPELINE                   │
│  - Save events to database                   │
│  - Write structured logs (JSONL)             │
│  - Track metrics                             │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│       6️⃣ OUTPUT PIPELINE                    │
│  - Format JSON response                      │
│  - Add metadata                              │
│  - Hide stack traces from client             │
│  - Return metrics                            │
└────────────────┬────────────────────────────┘
                 │
                 ▼
         ✨ RESPONSE TO FRONTEND
```

## Directory Structure

```
backend/
├── pipelines/
│   ├── __init__.py
│   ├── base.py              # Base classes for all stages
│   ├── validation.py        # Stage 1: Input validation
│   ├── context.py           # Stage 2: Context enrichment
│   ├── inference.py         # Stage 3: LLM inference
│   ├── transform.py         # Stage 4: Output transformation
│   ├── storage.py           # Stage 5: Data persistence
│   └── output.py            # Stage 6: Response formatting
│
├── services/
│   ├── __init__.py
│   ├── ollama_client.py     # Ollama API client
│   ├── logger.py            # Logging configuration
│   └── chat_pipeline_builder.py  # Pipeline factories
│
├── tools/
│   ├── add_event.py
│   ├── search_lore.py
│   └── ...
│
├── main.py                  # FastAPI app
├── chat.py                  # Legacy chat (being migrated)
└── database.py              # Database operations
```

## Key Features

### ✅ Modularity
Each stage is independent and testable. Swap implementations without breaking the pipeline.

### ✅ Observability
- Automatic timing metrics for each stage
- Structured JSON logging (JSONL format)
- Request tracking with unique IDs

### ✅ Error Handling
- Graceful degradation
- Retry logic at inference stage
- No raw stack traces exposed to clients

### ✅ Extensibility
- Add new stages easily
- Configure per-endpoint pipelines
- Plugin-style architecture

## Usage Examples

### Build a Chat Pipeline

```python
from services.chat_pipeline_builder import build_chat_pipeline

pipeline = build_chat_pipeline()

# Run with initial context
result = pipeline.run({
    'message': 'Tell me about Crystal Lake',
    'chat_history': [],
    'model': 'llama3.2:latest',
    'creative_mode': False
})

# Get response
response = result['final_output']
```

### Create a Custom Pipeline

```python
from pipelines.base import Pipeline, PipelineStage

class CustomStage(PipelineStage):
    def __init__(self):
        super().__init__("custom")
    
    def process(self, context):
        # Your logic here
        context['custom_data'] = 'processed'
        return context

# Build pipeline
pipeline = Pipeline("custom")
pipeline.add_stage(ValidationPipeline())
pipeline.add_stage(CustomStage())
pipeline.add_stage(OutputPipeline())
```

## Logging

All pipeline runs create structured logs in `logs/pipeline_YYYYMMDD.jsonl`:

```json
{
  "timestamp": "2025-10-18T12:34:56Z",
  "request_id": "abc-123",
  "model": "llama3.2:latest",
  "mode": {"creative": false, "strict": true},
  "metrics": {
    "validation": 0.001,
    "context_enrichment": 0.002,
    "inference": 2.345,
    "transformation": 0.015,
    "storage": 0.023,
    "output": 0.001,
    "total": 2.387
  },
  "inference_success": true,
  "validation_passed": true
}
```

## Benefits

1. **Testability**: Each stage can be unit tested independently
2. **Debugging**: Logs show exactly which stage failed and timing
3. **Performance**: Metrics help identify bottlenecks
4. **Security**: Validation and sanitization at every step
5. **Maintainability**: Clear separation of concerns
6. **Scalability**: Easy to add caching, rate limiting, etc.

## Migration Guide

Old code:
```python
@app.post("/chat")
async def chat(request: Request):
    body = await request.json()
    result = process_chat_message(body['message'])
    return result
```

New code:
```python
@app.post("/chat")
async def chat(request: Request):
    body = await request.json()
    
    pipeline = build_chat_pipeline()
    result = pipeline.run({
        'message': body['message'],
        'chat_history': body.get('history', []),
        'model': body.get('model', 'llama3.2:latest'),
        'creative_mode': body.get('creative_mode', True)
    })
    
    return result['final_output']
```

## Future Enhancements

- [ ] Caching layer (Redis)
- [ ] Rate limiting per user/session
- [ ] A/B testing different prompts
- [ ] Model routing (try multiple models)
- [ ] Async/parallel stages
- [ ] WebSocket streaming support
- [ ] Prometheus metrics export
