"""Moduł fizycznej wysyłki spersonalizowanych kartek świątecznych przez SMTP na podstawie kontrahenci.csv."""

from __future__ import annotations

import argparse
import copy
import os
import smtplib
import ssl
from pathlib import Path

from config import EXPORTS_DIR, load_config
from csv_manager import apply_contact_to_cfg, load_contacts
from export_bundle import build_eml_message, sync_github_pages_index

PAGES_URL = "https://mmscript.github.io/Swiateczne-zaliczenia-13.12/"


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def send_campaign(only_id: str | None = None, dry_run: bool = False) -> None:
    _load_dotenv()

    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "465"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASS", "")

    if not dry_run and (not smtp_user or not smtp_pass):
        raise SystemExit(
            "Brak danych SMTP_USER / SMTP_PASS. Uzupełnij plik .env (patrz .env.example) "
            "lub uruchom z flagą --dry-run, aby przetestować bez wysyłki."
        )

    base_cfg = load_config()
    contacts = load_contacts()
    index_path = sync_github_pages_index(base_cfg)

    gif_candidates = sorted(EXPORTS_DIR.glob("animacja_*.gif"))
    gif_path = gif_candidates[0] if gif_candidates else None

    targets = [c for c in contacts if not only_id or c["id"] == str(only_id)]
    if not targets:
        raise SystemExit(f"Nie znaleziono kontrahenta o id={only_id} w kontrahenci.csv")

    if dry_run:
        for c in targets:
            link = f"{PAGES_URL}?id={c['id']}&view=1"
            print(f"[DRY-RUN] Do: {c['email']} | {c['imie_zwrot']} ({c['firma']}) | Link: {link}")
        return

    context = ssl.create_default_context()
    server_cls = smtplib.SMTP_SSL if smtp_port == 465 else smtplib.SMTP
    with server_cls(smtp_host, smtp_port, context=context if smtp_port == 465 else None) as server:
        if smtp_port != 465:
            server.starttls(context=context)
        server.login(smtp_user, smtp_pass)

        for c in targets:
            email_addr = c.get("email", "").strip()
            if not email_addr or email_addr.endswith(".example.pl"):
                print(f"[POMINIĘTO] Adres testowy: {email_addr}")
                continue
            cfg_copy = copy.deepcopy(base_cfg)
            apply_contact_to_cfg(cfg_copy, c)
            msg = build_eml_message(
                cfg_copy,
                index_path=index_path,
                gif_path=gif_path,
                to_email=email_addr,
                pages_base_url=PAGES_URL,
                contact_id=c["id"],
            )
            msg["From"] = smtp_user
            del msg["X-Unsent"]
            server.send_message(msg)
            print(f"[WYSŁANO] {email_addr} -> {PAGES_URL}?id={c['id']}&view=1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wysyłka spersonalizowanych kartek B2B z CSV przez SMTP.")
    parser.add_argument("--id", dest="only_id", help="Wyślij tylko do wybranego ID z kontrahenci.csv (np. 1)")
    parser.add_argument("--dry-run", action="store_true", help="Symulacja wysyłki bez łączenia z serwerem SMTP")
    args = parser.parse_args()
    send_campaign(only_id=args.only_id, dry_run=args.dry_run)
