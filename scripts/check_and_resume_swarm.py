import json, urllib.request, os, sys, subprocess, shlex

def get_quota():
    key_path = os.path.expanduser('.openrouter_key')
    if not os.path.isfile(key_path):
        print('OpenRouter key not found')
        return None
    key = open(key_path).read().strip()
    req = urllib.request.Request('https://openrouter.ai/api/v1/auth/key', headers={'Authorization': f'Bearer {key}'})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())['data']
        return data
    except Exception as e:
        print('Error fetching quota:', e)
        return None

def main():
    quota = get_quota()
    if not quota:
        sys.exit(1)
    free_remaining = quota.get('limit_remaining')
    is_free = quota.get('is_free_tier')
    print('Quota info:', {'is_free_tier': is_free, 'limit_remaining': free_remaining})
    # If free tier and remaining > 0 (i.e., quota reset), resume swarm
    if is_free and free_remaining and float(free_remaining) > 0.0:
        print('Quota reset detected – resuming swarm')
        # Run the resume script
        try:
            subprocess.run(['python', 'scripts/openrouter_120_swarm.py', '--resume'], check=True)
        except subprocess.CalledProcessError as e:
            print('Error resuming swarm:', e)
    else:
        print('Quota not yet reset; will check again later')

if __name__ == '__main__':
    main()
