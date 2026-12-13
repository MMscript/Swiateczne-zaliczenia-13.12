"""Generator paczek e-mail (.eml) dla wszystkich kontrahentów z pliku kontrahenci.csv."""

from __future__ import annotations

import copy
import re
from pathlib import Path

from config import EXPORTS_DIR, load_config
from csv_manager import apply_contact_to_cfg, load_contacts
from export_bundle import build_eml_message, sync_github_pages_index


def run_batch_export() -> list[Path]:
    """Generuje gotowe pliki .eml dla każdego rekordu w kontrahenci.csv."""
    base_cfg = load_config()
    contacts = load_contacts()
    index_path = sync_github_pages_index(base_cfg)

    out_dir = EXPORTS_DIR / "kampania_csv"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Dołącz istniejący animowany podgląd GIF jeśli jest w eksporty/
    gif_candidates = sorted(EXPORTS_DIR.glob("animacja_*.gif"))
    gif_path = gif_candidates[0] if gif_candidates else None

    generated: list[Path] = []
    for contact in contacts:
        cfg_copy = copy.deepcopy(base_cfg)
        apply_contact_to_cfg(cfg_copy, contact)
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", contact.get("email", "kontrahent")).strip("_").lower()
        eml_path = out_dir / f"{contact['id']}_{slug}.eml"
        msg = build_eml_message(
            cfg_copy,
            index_path=index_path,
            gif_path=gif_path,
            to_email=contact.get("email", ""),
            contact_id=contact.get("id", ""),
        )
        eml_path.write_bytes(bytes(msg))
        generated.append(eml_path)
    return generated


if __name__ == "__main__":
    files = run_batch_export()
    print(f"Wygenerowano {len(files)} spersonalizowanych szkiców e-mail (.eml):")
    for p in files:
        print(" -", p)
