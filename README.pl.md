**Język:** [English](README.md) | **Polski**

# TraceProof — Otwarty Atlas Dowodów: zamienniki PFAS i mikroplastik

> Otwarty atlas dowodów toksyczności — bez streszczeń pisanych przez AI — dotyczący **nowych zamienników PFAS** (*regrettable substitutions*) oraz **mikroplastiku i nanoplastiku**, budowany bez kosztów chmury na lokalnych modelach otwartych i w 100% deterministycznej weryfikacji w Pythonie.

**Stan:** **Etap 2a-release (`Public Preview v0.2`, `ADR-008`) — `Validator v2.0.0` zamrożony pod recenzję zewnętrzną** (zamrożony snapshot `v0.1` zachowano w historii Git pod tagiem `v0.1-preview-frozen`). Dwujęzyczny (`EN | PL`) statyczny Atlas w [`site/`](site/) obejmuje **`1 049`** przesianych artykułów Europe PMC → **`706 PASS`** (`705` sparowanych) → **`375` wpisów potwierdzonych przez dwa modele** (`254 VERIFIED_CONSENSUS` + `121 CONSENSUS_AUDIT_ONLY`) oraz **`71 DISPUTED`** w **`124` niezależnych badaniach** dla **`31` substancji**, w tym **`23` bezpośrednie porównania (*head-to-head*)** (odblokowano `TFA`, `PFHpS` i `POLY:PVC` w `VERIFIED_CONSENSUS` oraz `PFMOBA` i `POLY:TWP` wyłącznie w `CONSENSUS_AUDIT_ONLY`; udział `Polystyrene (PS)` spadł do `16,0%`), z wynikiem regresji **`0/15`** fałszywych trafień (FPR) na `Gold Set v0.1` (`n = 94`, przygotowany z udziałem AI, *in-sample* dla `v2.0.0`, górna granica 95% CI Wilsona `20,4%`), **`0/19`** FPR na `Gold Set v0.2` (`n = 116`, z udziałem AI, częściowo *in-sample*, górna granica 95% CI Wilsona `16,8%`), **`0`** błędów bezpieczeństwa i prywatności oraz gotowym 25-krawędziowym Pakietem recenzenta ([PL](docs/20-pakiet-recenzenta-v0.2.pl.md) | [EN](docs/20-pakiet-recenzenta-v0.2.md)).

## W skrócie

Zamiast ufać streszczeniom pojedynczego chatbota, **TraceProof** oddziela **czytanie artykułów** od **deterministycznej weryfikacji**:
1. **Wyłącznie otwarte źródła (`CC-BY` / `CC0`, `SRC:MED`):** pełne artykuły JATS XML z Europe PMC; prace wycofane i przeglądy systematyczne są odfiltrowywane automatycznie, a korekty (errata) i manuskrypty autorskie są wyraźnie oznaczane.
2. **Wyłącznie pierwotne sekcje `Results`:** zero ekstrakcji z `Introduction` i `Discussion` (eliminacja cytowań z drugiej ręki).
3. **Niezależna ocena dwóch rodzin modeli:** dwie osobne otwarte rodziny LLM pracujące lokalnie za 0 zł (bez podglądu odpowiedzi drugiego modelu); obserwacja jednego modelu nigdy nie trafia do publicznego konsensusu.
4. **100% deterministyczny walidator (`src/traceproof/validator.py`, zamrożony `v2.0.0`):** zamknięty słownik `vocab/vocab_v1.json` (`EPA DTXSID` + `CAS` + polimery `POLY:*`), weryfikacja dosłownego cytatu znak po znaku (`jats-canon-v1`), stabilne 16-znakowe `edge_id`, reguły wyłapujące brak istotności w sąsiednich zdaniach, korekty `FDR`/`Bonferroni`, brak dawki eksperymentalnej, dwuwarstwowy filtr `TFA` oraz oczyszczanie znaków sterujących/bidi i izolacja przed prompt injection.
5. **Twardy zakaz etykiety „bezpieczny” (`no_observed_effect != safe`) i zero streszczeń AI:** dwujęzyczny (`EN | PL`) publiczny Atlas (`site/`) oraz eksporty (`JSONL`, `CSV`) są generowane deterministycznie z pełną atrybucją CC-BY/CC0 pod ścisłą polityką CSP (zero `'unsafe-inline'`, zero `innerHTML`, zero ciasteczek, zero zewnętrznych CDN-ów). Pola strukturalne (`dose_a`, `direction`, `evidence_tier`, `organism_group`, `endpoint_category`) są odczytywane przez AI, mogą zawierać błędy i wymagają weryfikacji przez człowieka; znak po znaku wobec źródłowego XML sprawdzany jest wyłącznie cytat.

## Struktura projektu (`src/traceproof/`)

- `src/traceproof/` — pakiet Pythona 3.10+ bez zależności zewnętrznych (`stdlib` only):
  - `vocab.py` — słownik zamknięty i 2-warstwowy matcher `TFA` / polimerów
  - `epmc.py` — klient Europe PMC z limitem zapytań (≥ 1,05 s/zapytanie) oraz kwerendami kohort i mianowników
  - `parser.py` — deterministyczny parser JATS XML (`jats-canon-v1`), bramki `D1`/`D2` i oczyszczanie wejścia
  - `validator.py` — zamrożony `Validator v2.0.0` (bramki `D3–D7`, poziom `in_silico`, reguły dla mieszanin, punktu biologicznego, braku wykrycia i dawki)
  - `consensus.py` — deterministyczne `edge_id`, `span_iou`, niezależny konsensus `D8` i zestawienie na poziomie badania
  - `llm.py` — ekstraktor zgodny z API OpenAI z prompt cachingiem i izolacją `<PASSAGE_DATA>`
  - `storage.py` — lokalna baza SQLite (WAL), metadane, `recheck-retractions` i eksport próbki do audytu. Domyślna baza: `data/traceproof_v2_preview.sqlite` (ta, z której powstała strona); inną wskazuje `--db <ścieżka>` przed nazwą komendy.
  - `render.py` — deterministyczny generator i synchronizator UI (`--ui-only`) kopiujący modułowe pliki z `src/traceproof/web/` (`index.html`, `atlas.css`, `i18n.js`, `atlas.js`, `site-config.json`, `icons/*.svg`, `_headers`) oraz eksportujący `JSONL`, `CSV`, `metadata.json`
  - `web/` — jedyne źródło prawdy dla dwujęzycznego (`EN | PL`) interfejsu Atlasu ze ścisłym CSP (zobacz [src/traceproof/web/README.md](src/traceproof/web/README.md))
  - `benchmark.py` — deterministyczny test regresyjny 0-GPU dla CI na przypiętych przez SHA-256 zbiorach `gold_set_v01.json` (`n = 94`, `0/15` FPR) i `gold_set_v02.json` (`n = 116`, `0/19` FPR)
  - `release.py` — eksporter czystego publicznego repozytorium `public_repo/` (z uruchomieniem testów i obu benchmarków Gold Set), paczki archiwalnej Zenodo `v0.2` (`.zenodo.json`, `datapackage.json`, dataset `CITATION.cff`, `SHA256SUMS.txt`, `traceproof-data-v0.2.zip`) oraz skaner AppSec i prywatności dla CI
  - `review.py` — deterministyczny moduł zliczania zwrotów z 25-krawędziowego Pakietu recenzenta (`score-review`: 95% przedziały ufności Wilsona dla Q1–Q3 i `STRICT_OK`/`OK_OR_PARTIAL`/`HARD_FLAGGED`, zgodność między recenzentami, tabela kandydatów do `CORRECTIONS.md` oraz bezpieczny eksport kandydatów `gold_set_v03` bez nadpisywania zamrożonych zbiorów)
  - `cli.py`, `__main__.py` — interfejs wiersza poleceń `python -m traceproof`
- `benchmarks/gold_set_v01.json` — zamrożony zbiór kontrolny 94 rekordów (SHA-256 przypięty w testach/CI; wspomagany AI i *in-sample* dla `Validator v2.0.0`: `0/15` negatywnego FPR, górna granica 95% CI Wilsona `20,4%`, `100%` precyzji `VERIFIED`, `18/18` pułapek — test regresyjny, nie estymata generalizacji)
- `benchmarks/gold_set_v02.json` — rozszerzony zbiór kontrolny 116 rekordów (`87` niezmienionych z `v01` + `7` `PMC9320915` z `in_silico_or_modeling` + `22` przypadki Etapu 2a+ pokrywające `in_silico`, `cell_free`, `plant_algae`, `microorganism`, `bird`, realne `TFA`, `PFMOBA`, `TWP`, `PVC`, mieszaniny i wycieki demograficzne; SHA-256 przypięty; wspomagany AI, częściowo *in-sample*, `0/19` FPR z górną granicą 95% CI Wilsona `16,8%` — czeka na zewnętrzną recenzję toksykologów)
- `vocab/vocab_v1.json` — zamknięty słownik 55 substancji (zamienniki PFAS, `TFA`, 5 dodatkowych nowych związków eterowych/fluoroalkilowych PFAS, 5 klasycznych komparatorów, 15 polimerów MP/NP) i 14 zamrożonych kategorii `endpoint_category`
- `site/` — gotowy dwujęzyczny (`EN | PL`, obsługa `?lang=pl` / `?lang=en` i deep-linków `#substance/<id>` / `#edge/<id>`) statyczny Atlas `TraceProof Public Preview v0.2` (`index.html`, `atlas.css`, `i18n.js`, `atlas.js`, `site-config.json`, `icons/*.svg`, `_headers`, `data/*`; zamrożony snapshot `v0.1` pod tagiem `v0.1-preview-frozen`)
- `tests/` — testy jednostkowe, regresyjne, benchmarkowe, paczki wydaniowej/Zenodo `v0.2`, zliczania recenzji (`review.py`), synchronizacji UI oraz AppSec/CSP `site/` (100% stdlib)
- `tests_e2e/` — przeglądarkowe testy E2E Playwright uruchamiane wobec lokalnego serwera z dokładnymi nagłówkami `site/_headers`
- `.github/workflows/ci.yml` — automatyczne CI GitHub Actions (akcje przypięte do pełnych SHA, `contents: read`, `timeout-minutes: 10`): główny job `verify` (Python `3.10`/`3.12`, 100% stdlib, zero `pip install`: testy + Gold Set v0.1 i v0.2 + skan AppSec/sync/prywatności) oraz osobny job `e2e-ui` (Playwright)
- `LICENSE` (kod MIT / dane, słownik i `benchmarks/` CC-BY 4.0), `CITATION.cff` (`0.2.0-preview`), `CONTRIBUTING.md` / `CONTRIBUTING.pl.md`, `CORRECTIONS.md` / `CORRECTIONS.pl.md`, `SECURITY.md` / `SECURITY.pl.md`, `.github/ISSUE_TEMPLATE/challenge-edge.yml`, `.github/pull_request_template.md`, `.github/FUNDING.yml`, `.gitattributes`, `pyproject.toml`

## Szybki start (zero zależności `pip`, Python 3.10+)

```bash
# 1. Testy jednostkowe, regresyjne i AppSec (70 testów), bramki Gold Set v0.1 + v0.2 i skan higieny CI
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v01.json
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v02.json
PYTHONPATH=src python -m traceproof check-hygiene

# 2. Podgląd lokalny dwujęzycznego Atlasu site/ (domyślnie EN; dopisz ?lang=pl dla wersji PL)
python -m http.server 8000 --bind 127.0.0.1 -d site

# 3. Budowa finalnej paczki pod publiczne repo GitHub i archiwum Zenodo v0.2 (--final blokuje placeholdery)
PYTHONPATH=src python -m traceproof package-release --final \
  --repo-url https://github.com/<owner>/<repo> \
  --site-url https://<domain>

# 4. Uruchomienie pipeline'u (Windows PowerShell: $env:PYTHONPATH="src")
PYTHONPATH=src python -m traceproof fetch --cohort pfas --limit 100 --skip-existing
PYTHONPATH=src python -m traceproof fetch --cohort pfas_tfa --limit 40 --target-pass 40 --skip-existing
PYTHONPATH=src python -m traceproof fetch-denominators --out data/epmc_denominators.json

# 5. Ślepa ekstrakcja 2 niezależnymi rodzinami modeli (klucz API przez zmienną środowiskową RDPFAS_API_KEY)
PYTHONPATH=src python -m traceproof extract --model <model_A> --family qwen --api-url http://127.0.0.1:8080/v1 --limit 500
PYTHONPATH=src python -m traceproof extract --model <model_B> --family gemma --api-url http://127.0.0.1:8080/v1 --limit 500

# 6. Re-walidacja (0 s GPU), kontrola retrakcji, konsensus D8 i budowa site/
PYTHONPATH=src python -m traceproof revalidate
PYTHONPATH=src python -m traceproof recheck-retractions
PYTHONPATH=src python -m traceproof consensus --model-a <model_A> --model-b <model_B>
PYTHONPATH=src python -m traceproof render-site --site-dir site --audit-scorecard data/audit_scorecard_v2.json --release-label "Public Preview v0.2"

# 7. Zliczanie zwrotów z 25-krawędziowego Pakietu recenzenta (95% Wilson CI + kandydaci CORRECTIONS.md)
PYTHONPATH=src python -m traceproof score-review \
  --input data/reviews/reviewer_01.csv \
  --edges site/data/traceproof_edges.jsonl \
  --out-md data/reviews/score_report.md \
  --out-json data/reviews/score_report.json \
  --out-gold-candidates data/reviews/gold_candidates_v03.json
```

## Dokumentacja i zasady

- **Statyczny Atlas (`EN | PL`):** [`site/`](site/) (uruchamiany przez lokalny serwer HTTP lub publiczną domenę Cloudflare Pages; przełącznik języka w górnej belce lub `?lang=pl`)
- **Krótki opis dla odbiorców:** [docs/BRIEF-PL.md](docs/BRIEF-PL.md) (PL) · [docs/BRIEF-EN.md](docs/BRIEF-EN.md) (EN)
- **Pakiet recenzenta (25 krawędzi `VERIFIED_CONSENSUS`):** [docs/20-pakiet-recenzenta-v0.2.pl.md](docs/20-pakiet-recenzenta-v0.2.pl.md) (PL) · [docs/20-pakiet-recenzenta-v0.2.md](docs/20-pakiet-recenzenta-v0.2.md) (EN)
- **Polityka korekt, retrakcji i otwarte punkty `v2.1` (`§6`):** [CORRECTIONS.pl.md](CORRECTIONS.pl.md) (PL) · [CORRECTIONS.md](CORRECTIONS.md) (EN)
- **Polityka bezpieczeństwa (AppSec, CSP, retrakcje i uwagi prawne):** [SECURITY.pl.md](SECURITY.pl.md) (PL) · [SECURITY.md](SECURITY.md) (EN)
- **Podsumowanie wydania i jawny audyt jakości (`v0.2`):** [docs/RELEASE-NOTES-v0.2.pl.md](docs/RELEASE-NOTES-v0.2.pl.md) (PL) · [docs/RELEASE-NOTES-v0.2.md](docs/RELEASE-NOTES-v0.2.md) (EN)
- **Jak współtworzyć i edytować UI:** [CONTRIBUTING.pl.md](CONTRIBUTING.pl.md) (PL) · [CONTRIBUTING.md](CONTRIBUTING.md) (EN) · [src/traceproof/web/README.md](src/traceproof/web/README.md)
- **Licencja:** [LICENSE](LICENSE) · **Cytowanie:** [CITATION.cff](CITATION.cff) · **Zgłoś zastrzeżenie do krawędzi:** [.github/ISSUE_TEMPLATE/challenge-edge.yml](.github/ISSUE_TEMPLATE/challenge-edge.yml)
