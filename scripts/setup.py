"""Create local credentials once, without overwriting existing configuration."""
import argparse
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--quiet", action="store_true", help="Do not print the generated password")
args = parser.parse_args()
target = root / "backend" / ".env"
if target.exists():
    print("Configuration already exists at backend/.env; it was preserved.")
else:
    password = secrets.token_urlsafe(24)
    template = (root / "backend" / ".env.example").read_text(encoding="utf-8")
    target.write_text(template.replace("ADMIN_PASSWORD=", "ADMIN_PASSWORD=" + password, 1), encoding="utf-8")
    print("Created backend/.env. Username: admin")
    if not args.quiet:
        print("Administrator password:", password)
    print("Keep this file private. Configure Wi-Fi and the LAN backend URL in firmware config.h.")

