import json
from solders.keypair import Keypair

with open("wallets/devnet.json", "r", encoding="utf-8") as f:
    secret = json.load(f)

keypair = Keypair.from_bytes(bytes(secret))

print("Public key / Wallet Address:")
print(keypair.pubkey())