import asyncio
import httpx
import json

async def test_ollama_non_stream():
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                'http://localhost:11434/api/generate',
                json={
                    'model': 'qwen2:7b',
                    'prompt': 'Hello',
                    'stream': False,
                    'options': {
                        'temperature': 0.3,
                        'top_p': 0.9,
                        'num_predict': 100
                    }
                }
            )
            print(f'Status Code: {response.status_code}')
            if response.status_code == 200:
                data = response.json()
                print(f'Response: {data.get("response", "")}')
            else:
                print(f'Error: {response.text}')
    except Exception as e:
        print(f'Exception: {e}')

if __name__ == "__main__":
    asyncio.run(test_ollama_non_stream())