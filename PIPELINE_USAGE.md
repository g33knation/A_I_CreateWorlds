# 🚀 Pipeline System Usage Guide

## What Changed?

Your Fantasy Lore MCP Server now has a **modular pipeline architecture**! This means every request flows through a series of well-defined stages, making the system more reliable, observable, and maintainable.

## Benefits

✅ **Automatic Retry Logic** - Inference failures automatically retry  
✅ **Structured Logging** - Every request logged in `logs/pipeline_YYYYMMDD.jsonl`  
✅ **Performance Metrics** - See exactly how long each stage takes  
✅ **Better Error Handling** - No more raw stack traces to users  
✅ **Hallucination Detection** - In strict mode, detect when AI makes things up  
✅ **Event Auto-Recording** - AI can trigger database writes with `[RECORD_EVENT:...]`  

## Quick Start

### Test the New Pipeline

**Frontend (no changes needed!)**
Your existing frontend works as-is. The `/chat` endpoint now uses the pipeline internally.

**Try the V2 endpoint:**
```bash
curl -X POST http://localhost:8080/v2/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me about Dunscaith",
    "model": "llama3.2:latest",
    "creative_mode": false,
    "history": []
  }'
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "response": "The archives contain 2 entries...",
    "model": "llama3.2:latest",
    "timestamp": "2025-10-18T12:34:56Z"
  },
  "metadata": {
    "metrics": {
      "validation": 0.001,
      "context_enrichment": 0.002,
      "inference": 2.345,
      "transformation": 0.015,
      "storage": 0.023,
      "output": 0.001,
      "total": 2.387
    },
    "mode": {"creative": false, "strict": true},
    "events_recorded": 0
  }
}
```

## Pipeline Stages Explained

### Stage 1: Validation ✅
- Validates inputs with Pydantic
- Sanitizes strings (removes null bytes, etc.)
- Rejects malformed requests early

### Stage 2: Context Enrichment 📝
- Adds timestamps
- Loads chat history
- Adds model metadata
- Tracks session info

### Stage 3: Inference 🧠
- Calls Ollama with retry logic (up to 3 attempts)
- Handles timeouts gracefully
- Applies temperature/sampling settings
- Temperature: 0.9 (creative) or 0.0 (strict)

### Stage 4: Transformation 🔄
- Parses AI response
- Extracts special markers like `[RECORD_EVENT:...]`
- Detects hallucinations in strict mode
- Sanitizes output

### Stage 5: Storage 💾
- Automatically records events to database
- Writes structured logs (JSONL format)
- Tracks all metrics

### Stage 6: Output 📤
- Formats clean JSON response
- Hides stack traces from users
- Includes timing metrics
- Returns metadata

## Logs

All requests create structured logs in `logs/pipeline_YYYYMMDD.jsonl`:

```json
{
  "timestamp": "2025-10-18T12:34:56Z",
  "request_id": "abc-123",
  "model": "llama3.2:latest",
  "mode": {"creative": false, "strict": true},
  "metrics": {
    "validation": 0.001,
    "inference": 2.345,
    "total": 2.387
  },
  "inference_success": true,
  "validation_passed": true
}
```

**View logs:**
```bash
# Tail live logs
tail -f logs/pipeline_$(date +%Y%m%d).jsonl

# View server logs
tail -f logs/server.log

# Find failed requests
grep '"inference_success": false' logs/pipeline_*.jsonl
```

## Metrics Dashboard

Track pipeline performance:

```python
import json
from pathlib import Path
from collections import defaultdict

# Load today's logs
log_file = Path(f"logs/pipeline_{date.today().strftime('%Y%m%d')}.jsonl")

total_time = []
stage_times = defaultdict(list)

for line in log_file.read_text().splitlines():
    data = json.loads(line)
    metrics = data.get('metrics', {})
    total_time.append(metrics.get('total', 0))
    for stage, time in metrics.items():
        if stage != 'total':
            stage_times[stage].append(time)

print(f"Average total time: {sum(total_time)/len(total_time):.3f}s")
for stage, times in stage_times.items():
    print(f"  {stage}: {sum(times)/len(times):.3f}s")
```

## Extending the Pipeline

### Add a Custom Stage

```python
from pipelines.base import PipelineStage

class CacheStage(PipelineStage):
    def __init__(self):
        super().__init__("cache")
        self.cache = {}
    
    def process(self, context):
        message = context.get('message')
        
        # Check cache
        if message in self.cache:
            self.logger.info("Cache hit!")
            context['cached_response'] = self.cache[message]
            context['skip_inference'] = True
        
        return context
```

### Build Custom Pipeline

```python
from pipelines.base import Pipeline
from pipelines.validation import ValidationPipeline
from pipelines.output import OutputPipeline

pipeline = Pipeline("custom")
pipeline.add_stage(ValidationPipeline())
pipeline.add_stage(CacheStage())
pipeline.add_stage(OutputPipeline())

result = pipeline.run({'message': 'test'})
```

## Troubleshooting

**Pipeline fails at inference:**
```
[inference] Error: Connection refused
```
→ Check if Ollama is running: `ollama list`

**Validation errors:**
```
{
  "status": "error",
  "error": {
    "type": "validation_error",
    "details": [...]
  }
}
```
→ Check your request matches the schema

**High hallucination score:**
```
[transformation] High hallucination score: 0.8
```
→ Switch to strict mode or use better model

## Migration from Old Code

**Old chat.py function:**
```python
result = process_chat_message(message, history, model)
```

**New pipeline:**
```python
from services.chat_pipeline_builder import build_chat_pipeline

pipeline = build_chat_pipeline()
result = pipeline.run({
    'message': message,
    'chat_history': history,
    'model': model
})
response = result['final_output']
```

## File Structure

```
backend/
├── pipelines/          ← 🆕 Pipeline stages
│   ├── base.py
│   ├── validation.py
│   ├── context.py
│   ├── inference.py
│   ├── transform.py
│   ├── storage.py
│   └── output.py
│
├── services/           ← 🆕 Shared services
│   ├── ollama_client.py
│   ├── logger.py
│   └── chat_pipeline_builder.py
│
├── endpoints/          ← 🆕 V2 endpoints
│   └── chat_v2.py
│
├── logs/               ← 🆕 Structured logs
│   ├── server.log
│   └── pipeline_YYYYMMDD.jsonl
│
├── tools/              ← Existing
├── main.py             ← Updated
├── chat.py             ← Legacy (still works)
└── database.py         ← Existing
```

## Next Steps

1. ✅ **Current**: Pipeline works with legacy `/chat` endpoint
2. 🔄 **Try**: Test `/v2/chat` endpoint
3. 📊 **Monitor**: Check `logs/` for metrics
4. 🎨 **Extend**: Add caching, rate limiting, etc.
5. 🚀 **Deploy**: Use metrics to optimize production

## Support

Questions? Check:
- `PIPELINE_ARCHITECTURE.md` - Full technical docs
- `backend/pipelines/` - Source code with comments
- Logs in `logs/` - Debug information

---

**Your pipeline is ready! 🎉** All existing features work as before, but now with better reliability, logging, and performance tracking.
