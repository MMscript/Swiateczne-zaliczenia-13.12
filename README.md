# Zimowa Symfonia Partnerstwa — Interaktywna Karta Świąteczna B2B

Zaawansowany projekt multimedialny z dwoma współpracującymi trybami:
1. **Desktopowe Studio w Pythonie (`pygame-ce` + `numpy`)** — pełna aplikacja z proceduralną syntezą dźwięku, cząsteczkami, edytorem danych i generatorem eksportów.
2. **Wersja Webowa na GitHub Pages (`index.html`)** — samowystarczalna, 1-plikowa strona HTML5 + Canvas + Web Audio API, dzięki której kontrahent otwiera kartkę i gra w mini-grę od razu po kliknięciu linku z maila (na komputerze i telefonie, bez żadnej instalacji!).

---

## Jak opublikować na GitHub Pages i wysłać link kontrahentowi

### Krok 1 — Wrzuć folder na swoje repozytorium GitHub
```bash
cd /Users/Mikolaj/Desktop/test/karta_swiateczna_b2b
git init
git add .
git commit -m "Interaktywna karta swiateczna B2B"
git branch -M main
git remote add origin https://github.com/<TWOJ_LOGIN>/<NAZWA_REPO>.git
git push -u origin main
```

### Krok 2 — Włącz GitHub Pages
1. Wejdź na swoje repozytorium na GitHubie → **Settings** → **Pages**.
2. W sekcji **Build and deployment** wybierz **Source: Deploy from a branch**.
3. Wybierz branch **`main`** oraz folder **`/ (root)`** i kliknij **Save**.
4. Po ok. minucie strona będzie aktywna pod adresem:
   `https://<TWOJ_LOGIN>.github.io/<NAZWA_REPO>/`

### Krok 3 — Wyślij spersonalizowany link mailem!
1. Otwórz swoją stronę z GitHub Pages i kliknij w lewym górnym rogu **„Personalizuj i kopiuj link”**.
2. Wpisz imię i firmę konkretnego kontrahenta oraz kliknij **„Zastosuj i kopiuj link”**.
3. Otrzymasz gotowy link z parametrami (np. `?dla=Panie+Marku&firma=NovaTech&view=1`), który wklejasz do maila!
   - Parametr `&view=1` ukrywa przyciski nadawcy, więc kontrahent widzi czystą, dedykowaną kartkę.
4. Dodatkowo w aplikacji desktopowej przycisk **„Eksport na maila (GIF+EML)”** generuje animowany plik `.gif` do wklejenia bezpośrednio w treść maila oraz gotowy szkic `.eml`.

---

## Struktura projektu

```text
karta_swiateczna_b2b/
├── index.html           # Gotowa strona WWW na GitHub Pages (HTML5 + Canvas + Web Audio)
├── main.py              # Aplikacja desktopowa w Pythonie (Pygame + NumPy)
├── config.py            # Konfiguracja, paleta barw, funkcje easingowe, FontManager
├── config.json          # Domyślne dane odbiorcy, nadawcy, życzeń i kamieni milowych
├── audio_engine.py      # Proceduralna synteza dźwięku NumPy (celesta, pad, SFX)
├── particles.py         # Zorza polarna, śnieg 3D-paralaksa, poświaty HDR, fajerwerki
├── ui_components.py     # Karty glassmorphism, wizualizator audio, Choinka Sukcesów
├── scenes.py            # Akt I (Koperta), Akt II (Mini-gra), Akt III (Finał), Modal
├── export_bundle.py     # Generator index.html, animowanego GIF i szkicu .eml
├── uruchom.command      # Szybkie uruchomienie aplikacji desktopowej na macOS
└── eksporty/            # Wygenerowane grafiki PNG, animacje GIF i szkice EML
```

---

## Uruchomienie studia desktopowego (Python)

```bash
cd /Users/Mikolaj/Desktop/test/karta_swiateczna_b2b
/Library/Developer/CommandLineTools/usr/bin/python3 main.py
```
Lub na innym komputerze:
```bash
pip install -r requirements.txt
python3 main.py
```
