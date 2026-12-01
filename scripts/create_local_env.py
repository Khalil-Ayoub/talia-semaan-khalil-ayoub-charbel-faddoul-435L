"""Generate a local Compose secret without printing or overwriting it."""
from pathlib import Path
import secrets

target = Path(__file__).resolve().parents[1] / '.env'
with target.open('x', encoding='utf-8') as output:
    output.write('SERVICE_SECRET=' + secrets.token_hex(32) + '\n')
    output.write('TOKEN_SIGNING_KEY=' + secrets.token_hex(32) + '\n')
    output.write('PREVIOUS_TOKEN_SIGNING_KEY=\n')
print('Created .env with a generated secret. Keep this file local.')
