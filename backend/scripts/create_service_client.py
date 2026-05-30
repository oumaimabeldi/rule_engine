import argparse
import os
import secrets
import string
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.service_client import ServiceClient
from app.repositories.service_client_repository import ServiceClientRepository


def generate_secret(length: int = 40) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or rotate an OAuth2 service client (client_id/client_secret)."
    )
    parser.add_argument("--client-id", required=True, help="Service client identifier")
    parser.add_argument(
        "--scopes",
        default="evaluate:run",
        help="Space-separated scopes, e.g. 'evaluate:run'",
    )
    parser.add_argument(
        "--secret",
        default=None,
        help="Optional secret to use. If omitted, a strong secret is generated.",
    )
    parser.add_argument(
        "--rotate-secret",
        action="store_true",
        help="If client exists, rotate secret and update scopes/activation.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    client_id = args.client_id.strip()
    scopes = " ".join(args.scopes.split())

    if not client_id:
        raise ValueError("client_id cannot be empty")

    raw_secret = args.secret or generate_secret()
    secret_hash = get_password_hash(raw_secret)

    db = SessionLocal()
    try:
        repo = ServiceClientRepository(db)
        existing = repo.get_by_client_id(client_id)

        if existing and not args.rotate_secret:
            print(f"Service client already exists: {existing.client_id} (id={existing.id})")
            print("Use --rotate-secret to rotate secret and update scopes.")
            return

        if existing and args.rotate_secret:
            existing.client_secret_hash = secret_hash
            existing.scopes = scopes
            existing.is_active = True
            db.commit()
            db.refresh(existing)
            saved = existing
            action = "UPDATED"
        else:
            client = ServiceClient(
                client_id=client_id,
                client_secret_hash=secret_hash,
                scopes=scopes,
                is_active=True,
            )
            saved = repo.create(client)
            action = "CREATED"

        print("=" * 72)
        print(f"SERVICE CLIENT {action}")
        print("=" * 72)
        print(f"id        : {saved.id}")
        print(f"client_id : {saved.client_id}")
        print(f"scopes    : {saved.scopes}")
        print(f"is_active : {saved.is_active}")
        print("-" * 72)
        print("CLIENT SECRET (shown once):")
        print(raw_secret)
        print("=" * 72)
        print("Store this secret securely in scoring project (.env / secret manager).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
