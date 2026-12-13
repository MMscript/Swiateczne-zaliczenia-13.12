# Zimowa Symfonia Partnerstwa — Interaktywna Karta Świąteczna B2B

Zaawansowany projekt multimedialny łączący aplikację desktopową w Pythonie (`pygame-ce` + `numpy`), edytowalną bazę kontrahentów CSV oraz interaktywną wersję webową opublikowaną na **GitHub Pages**.

**Podgląd na żywo (GitHub Pages):** https://mmscript.github.io/Swiateczne-zaliczenia-13.12/  
**Spersonalizowany link dla wiersza nr 1 (`monika.francuz@warszawa.merito.pl`):** https://mmscript.github.io/Swiateczne-zaliczenia-13.12/?id=1&view=1

---

## Baza kontrahentów (`kontrahenci.csv`) i edycja personalna

W repozytorium znajduje się plik [`kontrahenci.csv`](kontrahenci.csv) z przykładowymi rekordami (pierwszy rekord: `monika.francuz@warszawa.merito.pl` oraz fikcyjni partnerzy B2B).

### 1. Edycja na żywo na stronie WWW (`index.html`)
- Strona pobiera `kontrahenci.csv` bezpośrednio z repozytorium.
- Kliknięcie przycisku **„Baza CSV i Personalizacja”** otwiera **edytowalną tabelę**:
  - Edycja dowolnej komórki (`E-mail`, `Zwrot / Imię`, `Firma`, `Nagłówek`, `Życzenia`) aktualizuje kartkę i link w czasie rzeczywistym.
  - Można dodawać i usuwać wiersze, wczytać inny plik `.csv` z dysku oraz pobrać zmodyfikowany `kontrahenci.csv`.
  - Przycisk **„Kopiuj spersonalizowany link”** generuje unikalny URL dla wybranego kontrahenta, a **„Otwórz w poczcie (`mailto:`)”** otwiera gotową wiadomość zaadresowaną na jego e-mail.

### 2. Praca w Pythonie i masowy eksport paczek `.eml`
- W aplikacji desktopowej (`main.py`) przycisk **„Następny z bazy CSV >>”** przełącza odbiorców bezpośrednio z `kontrahenci.csv`.
- Skrypt [`batch_export.py`](batch_export.py) generuje spersonalizowane szkice wiadomości e-mail (`.eml`) z zaadresowanym polem `To:`, animacją GIF oraz indywidualnym linkiem `?id=<id>&view=1` dla każdego rekordu z CSV do folderu `eksporty/kampania_csv/`:
  ```bash
  /Library/Developer/CommandLineTools/usr/bin/python3 batch_export.py
  ```
- Skrypt [`send_emails.py`](send_emails.py) realizuje **fizyczną wysyłkę maili przez SMTP** (`smtplib`) na podstawie `kontrahenci.csv` (z pominięciem fikcyjnych domen `.example.pl`, ze wsparciem dla `--dry-run` oraz `--id`):
  ```bash
  cp .env.example .env   # wpisz SMTP_USER i SMTP_PASS (np. hasło aplikacji Gmail)
  python3 send_emails.py --dry-run
  python3 send_emails.py --id 1
  ```

---

## Struktura repozytorium

```text
├── index.html           # Interaktywna wersja webowa + edytor tabeli CSV (GitHub Pages)
├── kontrahenci.csv      # Baza odbiorców (e-mail, firma, spersonalizowane życzenia)
├── csv_manager.py       # Moduł odczytu/zapisu CSV w Pythonie
├── batch_export.py      # Generator masowej kampanii .eml na podstawie kontrahenci.csv
├── main.py              # Studio desktopowe w Pythonie (Pygame + NumPy)
├── config.py            # Konfiguracja, paleta barw, funkcje easingowe, FontManager
├── config.json          # Domyślna konfiguracja odbiorcy i kamieni milowych
├── audio_engine.py      # Proceduralna synteza dźwięku NumPy (celesta, pad, SFX)
├── particles.py         # Zorza polarna, śnieg 3D-paralaksa, poświaty HDR, fajerwerki
├── ui_components.py     # Karty glassmorphism, wizualizator audio, Choinka Sukcesów
├── scenes.py            # Akt I (Koperta), Akt II (Mini-gra), Akt III (Finał), Modal
├── export_bundle.py     # Generator index.html, animowanego GIF i szkiców .eml
├── uruchom.command      # Szybkie uruchomienie aplikacji desktopowej na macOS
└── eksporty/            # Wygenerowane grafiki PNG, animacje GIF i kampania EML
```

---

## Uruchomienie aplikacji desktopowej

```bash
pip install -r requirements.txt
python3 main.py
```
Na macOS (Command Line Tools):
```bash
/Library/Developer/CommandLineTools/usr/bin/python3 main.py
```
