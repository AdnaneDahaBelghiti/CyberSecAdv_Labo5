from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import hvac
import requests
import os
import base64

app = Flask(__name__)
CORS(app)

# Vault configuratie
VAULT_ADDR = os.getenv('VAULT_ADDR', 'http://127.0.0.1:8200')
VAULT_TOKEN = os.getenv('VAULT_TOKEN')

def get_vault_client():
    """Maak Vault client aan en controleer authenticatie"""
    client = hvac.Client(url=VAULT_ADDR, token=VAULT_TOKEN)
    
    if not client.is_authenticated():
        raise Exception("Vault authentication failed! Check VAULT_TOKEN")
    
    return client

def get_api_key_from_vault():
    """Haal API key op uit Vault tijdens runtime (niet persistent opgeslagen)"""
    try:
        client = get_vault_client()
        # Voor KV v2: gebruik secrets.kv.v2
        secret = client.secrets.kv.v2.read_secret_version(
            path='api-key',
            mount_point='secret'
        )
        return secret['data']['data']['key']
    except Exception as e:
        print(f"Error fetching API key: {e}")
        raise

@app.route('/')
def index():
    """Render de hoofdpagina"""
    return render_template('index.html')

@app.route('/get-info')
def get_info():
    """Part 5.A: Haal nieuws op van NewsAPI met key uit Vault"""
    try:
        # Haal API key op uit Vault (runtime, niet persistent)
        api_key = get_api_key_from_vault()
        
        # NewsAPI call - haal top headlines op
        url = f"https://newsapi.org/v2/top-headlines?country=us&apiKey={api_key}"
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()

            # Format de response voor betere weergave
            articles = data.get('articles', [])[:5]  # Toon eerste 5 artikelen
            formatted_articles = []
            
            
            for article in articles:
                formatted_articles.append({
                    'title': article.get('title'),
                    'description': article.get('description'),
                    'source': article.get('source', {}).get('name'),
                    'publishedAt': article.get('publishedAt'),
                    'url': article.get('url')
                })
            
            print(formatted_articles)

            return jsonify({
                "success": True,
                "message": "API key successfully retrieved from Vault at runtime",
                "api_key_prefix": api_key[:8] + "...",
                "total_results": data.get('totalResults'),
                "articles": formatted_articles
            })
        else:
            return jsonify({
                "success": False,
                "error": f"NewsAPI returned status {response.status_code}",
                "details": response.text
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/encrypt', methods=['POST'])
def encrypt_text():
    """Part 5.B: Versleutel tekst met Vault's encryption-as-a-service"""
    try:
        client = get_vault_client()
        plaintext = request.json.get('text', '')
        
        if not plaintext:
            return jsonify({"error": "No text provided"}), 400
        
        # Encode naar base64 zoals Vault vereist
        plaintext_b64 = base64.b64encode(plaintext.encode()).decode()
        
        # Versleutel met Vault Transit engine
        encrypted = client.secrets.transit.encrypt_data(
            name='my-encryption-key',
            plaintext=plaintext_b64
        )
        
        return jsonify({
            "success": True,
            "original_text": plaintext,
            "ciphertext": encrypted['data']['ciphertext'],
            "message": "Text encrypted using HashiCorp Vault Transit engine"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/decrypt', methods=['POST'])
def decrypt_text():
    """Bonus: Ontsleutel tekst (optioneel)"""
    try:
        client = get_vault_client()
        ciphertext = request.json.get('ciphertext', '')
        
        if not ciphertext:
            return jsonify({"error": "No ciphertext provided"}), 400
        
        # Ontsleutel met Vault Transit engine
        decrypted = client.secrets.transit.decrypt_data(
            name='my-encryption-key',
            ciphertext=ciphertext
        )
        
        # Decode van base64
        plaintext = base64.b64decode(decrypted['data']['plaintext']).decode()
        
        return jsonify({
            "success": True,
            "plaintext": plaintext
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == '__main__':
    # Controleer of VAULT_TOKEN is gezet
    if not VAULT_TOKEN:
        print("=" * 60)
        print("ERROR: VAULT_TOKEN environment variable not set!")
        print("=" * 60)
        print("\nSet it with:")
        print("  PowerShell: $env:VAULT_TOKEN = 'your-token-here'")
        print("  CMD:        set VAULT_TOKEN=your-token-here")
        print("  Linux/Mac:  export VAULT_TOKEN='your-token-here'")
        print("=" * 60)
        exit(1)
    
    print("=" * 60)
    print(f"Starting Flask application...")
    print(f"Vault Address: {VAULT_ADDR}")
    print(f"Application URL: http://localhost:5000")
    print("=" * 60)
    
    app.run(debug=True, port=5000)
