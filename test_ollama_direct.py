import asyncio
import httpx
import json

async def test_ollama():
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                'http://localhost:11434/api/generate',
                json={
                    'model': 'qwen2:7b',
                    'prompt': 'Hello',
                    'stream': True,
                    'options': {
                        'temperature': 0.3,
                        'top_p': 0.9,
                        'num_predict': 100
                    }
                }
            )
            print(f'Status Code: {response.status_code}')
            if response.status_code != 200:
                print(f'Error: {response.text}')
                return
            
            count = 0
            async for line in response.aiter_lines():
                if line.strip():
                    try:
                        data = json.loads(line)
                        if 'response' in data:
                            print(f'Token: {data["response"]}', end='', flush=True)
                            count += 1
                        if data.get('done', False):
                            print(f'\nCompleted after {count} tokens')
                            break
                    except json.JSONDecodeError:
                        continue
    except Exception as e:
        print(f'Exception: {e}')

if __name__ == "__main__":
    asyncio.run(test_ollama())