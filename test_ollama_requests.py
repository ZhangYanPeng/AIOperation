import requests
import json

def test_ollama_requests():
    try:
        print("Using requests library...")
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
        
        response = requests.post(
            'http://localhost:11434/api/generate',
            json=request_data,
            timeout=120
        )
        
        print(f'Status Code: {response.status_code}')
        print(f'Headers: {dict(response.headers)}')
        
        if response.status_code == 200:
            data = response.json()
            print(f'Response: {data.get("response", "")}')
        else:
            print(f'Error response: {response.text}')
            print(f'Error status: {response.status_code}')
            
    except Exception as e:
        print(f'Error: {type(e).__name__}: {e}')

if __name__ == "__main__":
    test_ollama_requests()