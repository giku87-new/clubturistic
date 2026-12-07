from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/hello')
def hello():
    return jsonify({"msg": "Hello world!"})

if __name__ == '__main__':
    # Run on port 5000 (default)
    app.run(host='0.0.0.0', port=5000)
