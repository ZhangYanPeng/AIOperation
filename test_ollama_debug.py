import asyncio
import httpx
import json

async def test_ollama_debug():
    try:
        print("Creating HTTP client...")
        async with httpx.AsyncClient(timeout=120.0) as client:
            print("Sending request...")
            request_data = {
                'model': 'qwen2:7b',
                'prompt': 'Hello',
                'stream': False,
                'options': {
                    'temperature': 0.3,
                    'top_p': 0.9,
                    'num_predict': 100
                }
            }
            print(f"Request data: {json.dumps(request_data, indent=2)}")
            
            try:
                response = await client.post(
                    'http://localhost:11434/api/generate',
                    json=request_data
                )
                print(f'Status Code: {response.status_code}')
                print(f'Headers: {dict(response.headers)}')
                
                if response.status_code == 200:
                    data = response.json()
                    print(f'Response: {data.get("response", "")}')
                else:
                    print(f'Error response: {response.text}')
                    print(f'Error status: {response.status_code}')
                    
            except httpx.RequestError as e:
                print(f'Request error: {type(e).__name__}: {e}')
            except httpx.HTTPStatusError as e:
                print(f'HTTP status error: {type(e).__name__}: {e}')
            except Exception as e:
                print(f'Unexpected error: {type(e).__name__}: {e}')
                
    except Exception as e:
        print(f'Client creation error: {type(e).__name__}: {e}')

if __name__ == "__main__":
    asyncio.run(test_ollama_debug())