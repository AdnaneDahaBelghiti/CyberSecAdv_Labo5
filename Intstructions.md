## Terminal 1 (powershell): Start Vault

- .\vault.exe server -dev
  - => Kopieer de Root Token (bijv: hvs.xxxxxxxxxxxxx)

## Terminal 2 (powershell): Setup en run applicatie

- $env:VAULT_ADDR = "http://127.0.0.1:8200"
- $env:VAULT_TOKEN = "hvs.xxxxxxxxxxxxx" # Plak hier je Root Token

### Enable secrets engines

- .\vault.exe secrets enable -path=secret kv-v2
- .\vault.exe secrets enable transit
- .\vault.exe write -f transit/keys/my-encryption-key

### Sla API key op

- .\vault.exe kv put secret/api-key key="7bc7f318f82f46f08f3ade8e131478dc"

### Installeer dependencies

- pip install -r requirements.txt

### Start de applicatie

- python app.py

## Open browser: http://localhost:5000

#### Let op: vault.exe en LICENSE.txt zijn weggelaten (te groot voor GitHub). Deze bestanden moeten handmatig in de map vault-app worden gezet om het project te laten werken.
