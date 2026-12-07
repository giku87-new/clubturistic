import json, urllib.request, os

token_path = r'C:/Users/geo/.gemini/antigravity/ori_token.txt'
with open(token_path) as f:
    token = f.read().strip()
url = 'https://openrouter.ai/api/v1/models'
req = urllib.request.Request(url, headers={'Authorization': f'Bearer {token}'})
with urllib.request.urlopen(req) as resp:
    data = json.load(resp)
free = []
for m in data.get('data', []):
    pricing = m.get('pricing', {})
    # pricing values might be numeric or string
    prompt_price = pricing.get('prompt')
    completion_price = pricing.get('completion')
    if float(prompt_price) == 0.0 and float(completion_price) == 0.0:
        free.append(m.get('id'))
print('Free models:')
for fid in free:
    print(fid)
