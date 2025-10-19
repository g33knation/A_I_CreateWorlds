#!/usr/bin/env python3
"""
Test script for the pipeline system
"""
import sys
from pathlib import Path

# Add current dir to path
sys.path.insert(0, str(Path(__file__).parent))

from services.chat_pipeline_builder import build_chat_pipeline
from chat import STRICT_PROMPT


def test_pipeline():
    """Test the chat pipeline end-to-end"""
    print("🧪 Testing Pipeline System\n")
    
    # Build pipeline
    print("1️⃣ Building pipeline...")
    pipeline = build_chat_pipeline()
    print(f"   ✓ Pipeline has {len(pipeline.stages)} stages\n")
    
    # Test data
    test_context = {
        'message': 'Tell me about Crystal Lake',
        'messages': [
            {'role': 'system', 'content': STRICT_PROMPT},
            {'role': 'user', 'content': 'Tell me about Crystal Lake'}
        ],
        'chat_history': [],
        'model': 'llama3.2:latest',
        'creative_mode': False,
        'temperature': 0.0,
        'top_p': 0.1,
        'search_results': [],
        'request_id': 'test-123'
    }
    
    # Run pipeline
    print("2️⃣ Running pipeline...")
    try:
        result = pipeline.run(test_context)
        
        # Show results
        print("\n✅ Pipeline completed successfully!\n")
        
        # Show metrics
        metrics = result.get('pipeline_metrics', {})
        print("📊 Performance Metrics:")
        for stage, time in metrics.items():
            if stage != 'total':
                print(f"   {stage}: {time:.3f}s")
        print(f"   {'─' * 30}")
        print(f"   Total: {metrics.get('total', 0):.3f}s\n")
        
        # Show output
        final_output = result.get('final_output', {})
        print("📤 Final Output:")
        print(f"   Status: {final_output.get('status')}")
        print(f"   Response length: {len(final_output.get('data', {}).get('response', ''))} chars")
        
        if final_output.get('status') == 'error':
            print(f"   Error: {final_output.get('error')}")
        
        print("\n✅ Test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_pipeline()
    sys.exit(0 if success else 1)
