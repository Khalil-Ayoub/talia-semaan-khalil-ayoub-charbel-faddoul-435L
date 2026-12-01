"""Generate a local Compose secret without printing or overwriting it."""
from pathlib import Path
import secrets

target = Path(__file__).resolve().parents[1] / '.env'
with target.open('x', encoding='utf-8') as output:
    output.write('SERVICE_SECRET=' + secrets.token_hex(32) + '\n')
print('Created .env with a generated secret. Keep this file local.')
