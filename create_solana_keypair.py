import json
from pathlib import Path
from solders.keypair import Keypair

wallet_dir = Path("wallets")
wallet_dir.mkdir(exist_ok=True)

keypair = Keypair()
secret_bytes = list(bytes(keypair))

output_file = wallet_dir / "devnet.json"

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(secret_bytes, f)

print("Wallet berhasil dibuat")
print("Path:", output_file)
print("Public key:", keypair.pubkey())