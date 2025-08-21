#!/usr/bin/env python3
"""
Test script for LangGraph streaming functionality
"""

import asyncio
import json
import requests
from typing import AsyncGenerator

async def test_langgraph_streaming():
    """Test the LangGraph streaming API"""
    
    # LangGraph API endpoint
    base_url = "http://localhost:8123"
    
    # Test input
    test_input = {
        "messages": [{"role": "user", "content": "Hello, can you help me with test planning?"}],
        "question": "Hello, can you help me with test planning?",
        "current_question": "Hello, can you help me with test planning?",
        "generation": "",
        "remaining_steps": 10,
        "evaluation_result": "",
        "confidence_score": 0.0,
        "evaluation_reasoning": "",
        "retry_count": 0,
        "query_transformation_history": [],
        "available_tool_configs": []
    }
    
    print("🚀 Testing LangGraph streaming...")
    print(f"📡 API URL: {base_url}")
    print(f"📝 Test input: {test_input['question']}")
    
    try:
        # Test 1: Check if server is running
        print("\n1️⃣ Testing server connectivity...")
        health_response = requests.get(f"{base_url}/health", timeout=5)
        if health_response.status_code == 200:
            print("✅ Server is running")
        else:
            print(f"❌ Server health check failed: {health_response.status_code}")
            return
            
        # Test 2: List available graphs
        print("\n2️⃣ Testing graph availability...")
        graphs_response = requests.get(f"{base_url}/graphs", timeout=5)
        if graphs_response.status_code == 200:
            graphs = graphs_response.json()
            print(f"✅ Found {len(graphs)} graphs: {[g['name'] for g in graphs]}")
        else:
            print(f"❌ Failed to get graphs: {graphs_response.status_code}")
            return
            
        # Test 3: Create a streaming run
        print("\n3️⃣ Testing stream creation...")
        stream_url = f"{base_url}/runs/stream"
        
        headers = {
            "Content-Type": "application/json",
        }
        
        payload = {
            "assistant_id": "qa_test_assistant",
            "input": test_input,
            "config": {
                "configurable": {
                    "thread_id": f"test-stream-{asyncio.get_event_loop().time()}"
                }
            }
        }
        
        print(f"📤 Sending request to: {stream_url}")
        print(f"📦 Payload: {json.dumps(payload, indent=2)}")
        
        # Make streaming request
        response = requests.post(stream_url, json=payload, headers=headers, stream=True, timeout=30)
        
        if response.status_code == 200:
            print("✅ Stream created successfully!")
            print("📥 Receiving stream data...")
            
            # Process the stream
            event_count = 0
            for line in response.iter_lines():
                if line:
                    event_count += 1
                    line_str = line.decode('utf-8')
                    print(f"📨 Event {event_count}: {line_str[:200]}...")
                    
                    # Parse SSE format
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            if 'messages' in data:
                                print(f"   💬 Messages: {len(data['messages'])}")
                            if 'generation' in data and data['generation']:
                                print(f"   🎯 Generation: {data['generation'][:100]}...")
                            if 'evaluation_result' in data and data['evaluation_result']:
                                print(f"   📊 Evaluation: {data['evaluation_result'][:100]}...")
                        except json.JSONDecodeError:
                            print(f"   ⚠️  Invalid JSON: {line_str[:100]}...")
                    
                    # Stop after 20 events to avoid spam
                    if event_count >= 20:
                        print("   ⏹️  Stopping after 20 events...")
                        break
                        
        else:
            print(f"❌ Stream creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to LangGraph server")
        print("💡 Make sure the server is running with: langgraph dev")
    except Exception as e:
        print(f"❌ Error during testing: {e}")

def test_frontend_integration():
    """Test the frontend chat service integration"""
    
    print("\n🎨 Testing frontend integration...")
    
    # Test the chat service
    try:
        import sys
        import os
        sys.path.append('tau/src/lib')
        
        from chat_service import chatService
        
        print("📡 Testing chat service initialization...")
        result = asyncio.run(chatService.initialize())
        print(f"✅ Chat service: {result}")
        
        print("📤 Testing message sending...")
        # Test non-streaming first
        response = asyncio.run(chatService.sendMessage("Hello, test message"))
        print(f"✅ Send message result: {response}")
        
    except ImportError as e:
        print(f"❌ Could not import chat service: {e}")
    except Exception as e:
        print(f"❌ Error testing frontend integration: {e}")

if __name__ == "__main__":
    print("🧪 LangGraph Streaming Test Suite")
    print("=" * 50)
    
    # Test backend streaming
    asyncio.run(test_langgraph_streaming())
    
    # Test frontend integration
    test_frontend_integration()
    
    print("\n✅ Test suite completed!") 