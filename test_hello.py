import requests

def test_hello_endpoint():
    resp = requests.get('http://127.0.0.1:5000/hello')
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"msg": "Hello world!"}
