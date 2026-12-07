import os, json, sys, requests

API_KEY = os.getenv('OPENROUTER_API_KEY') or os.getenv('ORIGIN_API_KEY')
if not API_KEY:
    print('Error: OpenRouter API key not found in environment variables')
    sys.exit(1)

endpoint = os.getenv('OPENROUTER_ENDPOINT', 'https://openrouter.ai/api/v1/chat/completions')

prompt = "Find all information about Gheorghe Frunza Andrei from Moldova Chisinau born in 1987. Provide sources and concise summary."

payload = {
    "model": "gpt-4o-mini",  # using a modern model; adjust if needed
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.2,
    "max_tokens": 1024,
    "stream": False,
}

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "antigravity-agent",
}

response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
if response.status_code != 200:
    print(f"Error: {response.status_code} {response.text}")
    sys.exit(1)

data = response.json()
# Print the raw JSON for easy downstream parsing
print(json.dumps(data, indent=2))
