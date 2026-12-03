"""Rotate Talia's token signing key in the local ignored .env without exposing it."""
import argparse
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--retire-previous', action='store_true')
    args = parser.parse_args()
    target = Path(__file__).resolve().parents[1] / '.env'
    lines = target.read_text(encoding='utf-8').splitlines()
    values = dict(line.split('=',1) for line in lines if '=' in line and not line.startswith('#'))
    if args.retire_previous:
        # Removing the grace key makes tokens signed only by that key invalid.
        values['PREVIOUS_TOKEN_SIGNING_KEY'] = ''
    else:
        current = values.get('TOKEN_SIGNING_KEY', values.get('SERVICE_SECRET', ''))
        if len(current) < 32:
            raise SystemExit('Initialize a valid current key first')
        values['PREVIOUS_TOKEN_SIGNING_KEY'] = current
        # Retain the old key for verification while new tokens use the new key.
        values['TOKEN_SIGNING_KEY'] = secrets.token_hex(32)
    # No key material is logged; replace atomically on the same volume.
    temporary = target.with_name('.env.rotate-temp')
    temporary.write_text('\n'.join(key+'='+value for key,value in values.items())+'\n', encoding='utf-8')
    temporary.replace(target)
    print('Previous key retired.' if args.retire_previous else 'Current key rotated; previous key retained for the grace period.')
    print('Apply with docker compose up -d --force-recreate users logs notifications (then recreate other services before retiring a legacy shared key).')


if __name__ == '__main__':
    main()
