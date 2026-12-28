**Język:** [English](SECURITY.md) | **Polski**

# Polityka bezpieczeństwa (Security Policy)

## Wspierane wersje

| Wersja | Status | Uwagi |
|---|---|---|
| `0.2.0-preview` (`Public Preview v0.2`) | Wspierana | Aktywny publiczny Atlas (`site/`), zamrożony `Validator v2.0.0`, automatyczne bramki higieny CI |
| `v0.1-preview-frozen` (tag Git) | Wyłącznie archiwalna | Zamrożony snapshot historyczny; bez backportów |

## Architektura i powierzchnia ataku

TraceProof zaprojektowano tak, aby powierzchnia ataku była możliwie najmniejsza:
- **W 100% statyczny frontend (`site/`):** udostępniany ze ścisłą polityką Content Security Policy (`default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'`) oraz nagłówkami `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin` i HSTS (`site/_headers`).
- **Bez niebezpiecznych operacji DOM i zewnętrznych zasobów:** zero `'unsafe-inline'`, zero `innerHTML`/`outerHTML`/`insertAdjacentHTML`/`eval`, zero ciasteczek, zero skryptów analitycznych i trackerów, zero zewnętrznych CDN-ów i fontów. Parametr zapytania (`?lang=`) oraz routing hashy (`#substance/<id>`, `#edge/<id>`) są sprawdzane na ścisłej liście dozwolonych wartości (allowlista).
- **Zero backendu i brak zbierania danych użytkowników przez projekt:** brak kont, logowania, sesji serwerowych i baz użytkowników. Atlas wyświetla wyłącznie bibliograficzne nazwiska autorów wymagane atrybucją CC-BY/CC0 otwartych publikacji naukowych z Europe PMC; dostawcy hostingu (Cloudflare Pages, GitHub) mogą przetwarzać dane techniczne, takie jak adresy IP, zgodnie z własnymi politykami prywatności.
- **Brak dynamicznego wykonywania kodu z założenia i zero zewnętrznych zależności Pythona:** cały rdzeń pakietu (`src/traceproof/`) korzysta wyłącznie z biblioteki standardowej Pythona 3.10+ (zero paczek `pip install`). Źródłowe pliki XML i tekst traktujemy ściśle jako niezaufane dane z granicami izolacji przed prompt injection (`<PASSAGE_DATA>`), usuwaniem znaków sterujących/bidi Unicode, wyrażeniami regularnymi odpornymi na ReDoS, walidacją schematu HTTPS oraz zabezpieczeniem eksportów CSV przed wstrzykiwaniem formuł.
- **Zabezpieczenie łańcucha dostaw w CI:** `.github/workflows/ci.yml` działa z minimalnymi uprawnieniami `contents: read` i przypina wszystkie akcje GitHub Actions do pełnych 40-znakowych commit SHA (`persist-credentials: false`). Główny job `verify` działa w 100% na stdlib (zero `pip install`) i wymusza testy, oba zbiory Gold Set, synchronizację UI oraz skan AppSec/CSP/SVG/prywatności (`python -m traceproof check-hygiene`). Osobny job `e2e-ui` uruchamia przeglądarkowe testy Playwright wobec dokładnych nagłówków `site/_headers`, instalując przypięte zależności wyłącznie z weryfikacją sum kontrolnych (`pip install --require-hashes`).

## Zgłaszanie luk bezpieczeństwa (AppSec)

Jeśli wykryjesz podatność w statycznym Atlasie TraceProof (`site/`), konfiguracji CSP, walidacji URL/DOM, zabezpieczeniach eksportów CSV/JSONL, parserze XML (np. ReDoS lub XXE) albo w skryptach wydaniowych i CI:

- **Zgłoś ją prywatnie przez GitHub Security Advisories:** przejdź do zakładki **Security → Advisories → Report a vulnerability** w repozytorium GitHub.
- **Nie** otwieraj publicznego zgłoszenia (Issue) dla niezałatanych luk bezpieczeństwa.
- Dołącz proszę:
  - Krótki opis podatności oraz wskazanie pliku, adresu URL lub polecenia CLI.
  - Kroki reprodukcji krok po kroku (i ewentualny przykład payloadu PoC).
  - Zaobserwowany skutek (np. obejście CSP, DOM XSS, wstrzyknięcie formuły, path traversal, wyciek danych prywatnych).

*(Dla ochrony prywatności opiekunów nie publikujemy prywatnego adresu e-mail; GitHub Security Advisories zapewnia uwierzytelniony, prywatny kanał zgłoszeń.)*

## Zgłaszanie błędów naukowych, retrakcji, atrybucji i uwag prawnych

- **Błędy ekstrakcji lub klasyfikacji, artykuły wycofane (retrakcje) oraz brakujące errata:** skorzystaj z gotowego formularza **Challenge an Evidence Edge** ([.github/ISSUE_TEMPLATE/challenge-edge.yml](.github/ISSUE_TEMPLATE/challenge-edge.yml)) albo kliknij **Zgłoś błąd** na dowolnej karcie Atlasu, podając 16-znakowy kod `edge_id` oraz `PMCID`. Pełny opis procedury i dziennik korekt znajdziesz w [CORRECTIONS.pl.md](CORRECTIONS.pl.md) ([EN](CORRECTIONS.md)).
- **Licencje, atrybucja CC-BY/CC0 lub zgłoszenia prawne (takedown):** publiczne uwagi dotyczące atrybucji można zgłaszać przez `.github/ISSUE_TEMPLATE/challenge-edge.yml` (opcja *License / attribution concern*). Jeśli zgłoszenie prawne lub licencyjne wymaga kontaktu prywatnego, prześlij je również przez **GitHub Security Advisories** w tym repozytorium, wskazując `PMCID` / `edge_id` oraz podstawę zgłoszenia.

## Oczekiwany tryb reakcji

TraceProof to niezależny, wolontariacki projekt open-science prowadzony *pro bono* bez komercyjnego SLA. Zasadne zgłoszenia rozpatrujemy w miarę możliwości (tryb *best-effort*):
- Potwierdzone luki bezpieczeństwa, CSP i prywatności traktujemy priorytetowo przed kolejnym wydaniem publicznym (z możliwością uznania autorstwa zgłoszenia po publikacji poprawki).
- Potwierdzone retrakcje lub błędy ekstrakcji trwale usuwamy z publicznych widoków (`retraction_ok = 0` albo `AUDIT_REJECTED`) i odnotowujemy w [CORRECTIONS.pl.md](CORRECTIONS.pl.md) ([EN](CORRECTIONS.md)).

## Poza zakresem

- Fałszywe alarmy automatycznych skanerów wynikające z tego, że witryna jest w pełni statyczna (np. brak logowania, brak ciasteczek CSRF czy serwerowego limitowania zapytań).
- Spory merytoryczne wewnątrz samych recenzowanych artykułów z Europe PMC (właściwym miejscem są redakcje czasopism albo formularz `challenge-edge.yml`, nie zgłoszenie luki bezpieczeństwa).
- Niepromowane wyniki pojedynczego modelu (`SINGLE_MODEL`) lub wpisy sporne (`DISPUTED`), które są już wykluczone ze zweryfikowanego konsensusu.
