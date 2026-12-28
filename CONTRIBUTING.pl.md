**Język:** [English](CONTRIBUTING.md) | **Polski**

# Jak współtworzyć TraceProof

Dziękujemy za pomoc w budowaniu otwartej, weryfikowalnej słowo w słowo bazy dowodów toksykologicznych. Możesz pomóc bez pisania ani jednej linijki kodu — albo rozwijając warstwę UI, dokumentację i testy.

## Jak możesz pomóc

### 1. Sprawdź jeden cytat (2 minuty)
- Otwórz dowolną kartę w Atlasie TraceProof i kliknij **Zgłoś błąd**.
- Formularz [Challenge an Evidence Edge](.github/ISSUE_TEMPLATE/challenge-edge.yml) automatycznie uzupełni `edge_id` i `PMCID`.
- Potwierdzone błędy oznaczamy trwale jako `AUDIT_REJECTED`, usuwamy z publicznego Atlasu i dokumentujemy w [CORRECTIONS.pl.md](CORRECTIONS.pl.md).

### 2. Wypełnij 25-krawędziowy Pakiet Recenzenta (~30 minut)
- Przygotowany dla toksykologów, autorów badań, organizacji pozarządowych (NGO) i dziennikarzy naukowych.
- Instrukcja i 25 krawędzi `VERIFIED_CONSENSUS`: [docs/20-pakiet-recenzenta-v0.2.pl.md](docs/20-pakiet-recenzenta-v0.2.pl.md) ([English](docs/20-pakiet-recenzenta-v0.2.md)).
- Recenzenci mogą wyrazić zgodę na publiczne uznanie w sekcji *Acknowledgments*.

### 3. Rozwijaj warstwę frontendu (`src/traceproof/web/`)
- Edytuj wyłącznie pliki w [`src/traceproof/web/`](src/traceproof/web/) (nie edytuj bezpośrednio plików w `site/` — zobacz [src/traceproof/web/README.md](src/traceproof/web/README.md)).
- Zsynchronizuj zmiany UI do `site/` **bez dotykania zamrożonych danych `site/data/*`**:
  ```bash
  PYTHONPATH=src python -m traceproof render-site --ui-only
  ```

### 4. Kod, testy i dokumentacja
- Rdzeń pakietu (`src/traceproof/`) musi pozostać w **100% oparty o bibliotekę standardową Pythona 3.10+** (`dependencies = []` w `pyproject.toml`).
- Nie modyfikuj zamrożonego `Validator v2.0.0` (`src/traceproof/validator.py`), `vocab/vocab_v1.json`, `benchmarks/gold_set_v01.json`, `benchmarks/gold_set_v02.json` ani `site/data/*` poza zatwierdzonym kamieniem milowym `v2.1`.

## Twarde inwarianty projektu

Każdy Pull Request musi zachować:
1. **Zakaz etykiety „bezpieczny” (`no_observed_effect != safe`):** nigdy nie oznaczamy substancji jako „bezpiecznej”, a `no_observed_effect` nigdy nie jest zielone.
2. **Ścisłe Content Security Policy (`site/_headers`):** zero `'unsafe-inline'`, zero stylów/skryptów inline, zero zewnętrznych CDN-ów i fontów, zero niebezpiecznych sinków DOM (`innerHTML`, `eval`, `DOMParser`, `srcdoc` itd.), zero ciasteczek i `localStorage`.
3. **Zero streszczeń pisanych przez AI:** każdy rekord kotwiczy dosłowny cytat z sekcji `Results` publikacji `CC-BY` / `CC0` w Europe PMC.
4. **Prywatność i neutralność:** zero ścieżek osobistych, adresów e-mail, sekretów, tokenów API oraz przypisań do producentów chemikaliów.

## Weryfikacja lokalna przed otwarciem PR

```bash
# 1. Testy jednostkowe, regresyjne, AppSec i synchronizacji UI (stdlib-only)
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v

# 2. Deterministyczne bramki regresyjne Gold Set
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v01.json
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v02.json

# 3. Pełny skan AppSec, CSP, allowlisty SVG, synchronizacji UI i prywatności
PYTHONPATH=src python -m traceproof check-hygiene

# 4. Testy E2E w przeglądarce z dokładnymi nagłówkami site/_headers (jednorazowa instalacja w venv z weryfikacją hashy)
python -m pip install --require-hashes -r tests_e2e/requirements-e2e.txt
python -m playwright install chromium
python tests_e2e/test_atlas_e2e.py
```

> **Uwaga przed publikacją:** Na produkcję (Cloudflare Pages / publiczne repo) wdrażaj wyłącznie czystą paczkę wygenerowaną przez `python -m traceproof package-release --final --repo-url ... --site-url ...`, nigdy surowe placeholdery z repozytorium roboczego.

## Zgłaszanie luk bezpieczeństwa

Luki bezpieczeństwa (AppSec, obejście CSP, XSS, wstrzykiwanie formuł, wyciek prywatności) zgłaszaj prywatnie przez **GitHub Security Advisories** zgodnie z [SECURITY.pl.md](SECURITY.pl.md).
