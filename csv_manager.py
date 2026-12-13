"""Obsługa bazy kontrahentów w pliku kontrahenci.csv."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from config import APP_DIR

CSV_PATH = APP_DIR / "kontrahenci.csv"
CSV_FIELDS = ["id", "email", "imie_zwrot", "firma", "naglowek", "zyczenia_1", "zyczenia_2"]


def load_contacts(path: Path = CSV_PATH) -> List[Dict[str, str]]:
    """Wczytuje listę kontrahentów z pliku CSV."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows: List[Dict[str, str]] = []
        for idx, row in enumerate(reader, start=1):
            clean = {k: (row.get(k) or "").strip() for k in CSV_FIELDS}
            if not clean["id"]:
                clean["id"] = str(idx)
            rows.append(clean)
        return rows


def save_contacts(rows: List[Dict[str, str]], path: Path = CSV_PATH) -> None:
    """Zapisuje listę kontrahentów z powrotem do pliku CSV (UTF-8)."""
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            out = {k: (row.get(k) or "").strip() for k in CSV_FIELDS}
            out["id"] = out["id"] or str(idx)
            writer.writerow(out)


def apply_contact_to_cfg(cfg: Dict[str, Any], contact: Dict[str, str]) -> Dict[str, Any]:
    """Aktualizuje słownik konfiguracji kartki danymi wybranego kontrahenta z CSV."""
    cfg["recipient_email"] = contact.get("email", "")
    cfg["recipient_name"] = contact.get("imie_zwrot") or "Szanowny Partnerze"
    cfg["recipient_company"] = contact.get("firma") or "Firma Partnerska"
    cfg["greeting_title"] = contact.get("naglowek") or "Wesołych Świąt!"

    lines = list(cfg.get("greeting_lines", []))
    while len(lines) < 2:
        lines.append("")
    if contact.get("zyczenia_1"):
        lines[0] = contact["zyczenia_1"]
    if contact.get("zyczenia_2"):
        lines[1] = contact["zyczenia_2"]
    cfg["greeting_lines"] = lines
    return cfg
