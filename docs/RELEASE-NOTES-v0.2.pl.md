**Język:** [English](RELEASE-NOTES-v0.2.md) | **Polski**

# TraceProof Public Preview `v0.2` — Podsumowanie wydania i jawny audyt jakości

- **Wersja wydania:** `0.2.0-preview` (`Public Preview v0.2`, zamrożony `Validator v2.0.0`)
- **Snapshot archiwalny:** zamrożone `v0.1` zachowano w historii Git pod tagiem `v0.1-preview-frozen`
- **Licencje:** Kod `MIT` · Dane, słownik i benchmarki `CC-BY 4.0` (z pełną atrybucją autorów otwartych badań `CC-BY` / `CC0` w Europe PMC)

---

## 1. Co zmieniło się między `v0.1` a `v0.2`

| Metryka | `v0.1` (snapshot bazowy) | `v0.2` (`Public Preview v0.2`) | Zmiana |
|---|---:|---:|---|
| Deterministyczny walidator | `1.0.0` | `2.0.0` (zamrożony pod recenzję) | Domknięto 6/6 otwartych celów `v0.1` (`CORRECTIONS.pl.md §5`) + poziom `in_silico` |
| Przesiane otwarte prace badawcze (`PASS`) | `608` (`607` sparowanych) | `706` (`705` sparowanych) | `+98` (`+16,1%`) |
| Unikalne badania w konsensusie | `92` | `124` | `+32` (`+34,8%`) |
| Wpisy `VERIFIED_CONSENSUS` | `204` | `254` | `+50` (`+24,5%`) |
| Wpisy `CONSENSUS_AUDIT_ONLY` | `81` | `121` | `+40` (`+49,4%`) |
| **Łącznie potwierdzone wpisy konsensusu** | **`285`** | **`375`** | **`+90` (`+31,6%`)** |
| Wpisy `DISPUTED` (jawnie oznaczone, poza konsensusem) | `56` | `71` | `+15` |
| Wpisy `AUDIT_REJECTED` (wykluczone z publicznego Atlasu) | `10` | `10` | `10/10` wyłapywane automatycznie |
| Unikalne substancje z konsensusem | `26` | `31` | `+5` (`TFA`, `PFMOBA`, `PFHpS`, `POLY:PVC`, `POLY:TWP`) |
| Bezpośrednie porównania *Head-to-Head* (zamiennik vs klasyk) | `19` | `23` | `+4` |
| Udział `Polystyrene (PS)` w konsensusie | `19,3%` (`55/285`) | `16,0%` (`60/375`) | `-3,3 pp` |
| Mikroplastiki inne niż PS (`PE+PET+PVC+PP+PLA+TWP`) | `14` | `65` | `+51` (`+364,3%`) |

### Kluczowe nowości silnika i interfejsu
- **Utwardzenie `Validator v2.0.0` (`CORRECTIONS.pl.md §5`):** dedykowany poziom `in_silico` i strażnik modelowania komputerowego (`in_silico_or_modeling`), strażnik mieszanin wieloskładnikowych (`mixture_component_attribution`), wymóg biologicznego/klinicznego punktu końcowego dla `human_observational` + `other_biological`, strażnik analitycznego braku wykrycia (`non_detection_not_toxicological`), rozszerzone reguły `FDR` i szerokich przedziałów ufności, flaga `combined_results_discussion`, informacyjny badge `descriptive_without_p_value` oraz odporne na ReDoS sprawdzanie dawki eksperymentalnej.
- **Kontrola retrakcji i erratów:** wszystkie `706` prac `PASS` sprawdzono ponownie w Europe PMC bez filtra `OPEN_ACCESS` → `0` retrakcji; `9` prac z opublikowanym erratem (z których 3 wnoszą wpisy do `v0.2`) pozostaje zablokowanych przed automatyczną promocją do `VERIFIED_CONSENSUS` i jest wyraźnie oznaczonych.
- **Nowy interfejs Atlasu (`src/traceproof/web/` → `site/`):** mapa wszystkich wyników i wyszukiwarka na starcie, profile substancji, macierz z panelem zdań pogrupowanych według badań, porównania z informacją, na kim badano, widoczne zastrzeżenia przy wynikach, prosty język w `EN | PL`, zablokowane CSP (`site/_headers`) oraz automatyczne testy E2E Playwright w CI.

---

## 2. Audyty jakości i testy regresyjne CI (jawne ujawnienie ograniczeń)

> **Ważna uwaga metodologiczna:** Zgodność dwóch modeli odfiltrowuje szum ekstrakcji, ale **nie eliminuje** skorelowanych błędów modeli. Wszystkie poniższe audyty oraz zbiory Gold Set zostały przeprowadzone wspomagająco przez AI i **czekają na niezależną recenzję ludzką toksykologów**. Recenzja zewnętrzna rusza wraz z 25-krawędziowym Pakietem Recenzenta ([PL](20-pakiet-recenzenta-v0.2.pl.md) | [EN](20-pakiet-recenzenta-v0.2.md)).

### Łączne audyty próbek (`n = 110` promowanych wpisów konsensusu, wspomagane AI)

Zestawienie łączy cztery rundy audytów (próby losowe i celowane zebrane w toku prac nad `v0.1` i `v0.2`; wynik ma charakter opisowy i nie jest czystą estymatą losową dla samego `v0.2`):

| Przekrój / Kierunek | Zaudytowano (`n`) | Ściśle poprawne | Poprawne + graniczne | Twarde błędy | Ściśle poprawne (95% CI Wilsona) | Poprawne + graniczne (95% CI Wilsona) |
|---|---:|---:|---:|---:|---:|---:|
| `adverse_effect` (4 rundy łącznie) | 75 | 58 | 70 | 5 | 77,3% (66,7%–85,3%) | 93,3% (85,3%–97,1%) |
| `no_observed_effect` (4 rundy łącznie) | 16 | 10 | 15 | 1 | 62,5% (38,6%–81,5%) | 93,8% (71,7%–98,9%) |
| `unclear` (4 rundy łącznie) | 19 | 19 | 19 | 0 | 100,0% (83,2%–100,0%) | 100,0% (83,2%–100,0%) |
| **Wszystkie promowane wpisy łącznie** | **110** | **87** | **104** | **6** | **79,1% (70,6%–85,6%)** | **94,5% (88,6%–97,5%)** |
| Tylko ostatnia celowana fala pokrycia (`Validator v2.0.0`) | 25 | 22 | 25 | 0 | 88,0% (70,0%–95,8%) | 100,0% (86,7%–100,0%) |

- W ostatniej celowanej fali (`n = 25`) wynik `0/25` twardych błędów odpowiada **górnej granicy 95% przedziału ufności Wilsona wynoszącej `13,3%`** — nie oznacza to zerowego poziomu błędów w całej bazie.
- We wszystkich audytach: **`0` etykiet „bezpieczny” (`safe`)**, **`0` fałszywych trafień `TFA`** (*trans fatty acids* / odczynniki HPLC) oraz **`0` wycieków cytowań wtórnych z przeglądów systematycznych** po utwardzeniu filtra tytułów.

### Deterministyczne bramki regresyjne CI (0 s GPU, `benchmarks/`)
Oba zbiory Gold Set powstały z udziałem AI i są w całości lub częściowo *in-sample* dla `Validator v2.0.0` (rozwijanego pod domknięcie znanych klas błędów) — służą jako **bramki regresyjne CI**, nie estymata trafności na nowych danych:
- **`benchmarks/gold_set_v01.json` (`n = 94`):** precyzja `VERIFIED` `58/58 (100,0%)`, wykrywalność pułapek `18/18 (100,0%)`, negatywny FPR obniżony z `7/15 (46,7%)` do **`0/15 (0,0%)`** (górna granica 95% CI Wilsona **`20,4%`**), `0` etykiet `safe`.
- **`benchmarks/gold_set_v02.json` (`n = 116`):** precyzja `VERIFIED` `64/64 (100,0%)`, wykrywalność pułapek `36/36 (100,0%)`, negatywny FPR **`0/19 (0,0%)`** (górna granica 95% CI Wilsona **`16,8%`**), `109/109 (100,0%)` stabilności `edge_id`, `0` etykiet `safe`.

---

## 3. Jawne otwarte punkty zaplanowane na `v2.1`

`Validator v2.0.0` jest celowo zamrożony na czas zewnętrznej recenzji toksykologicznej, aby każdy wynik z Pakietu Recenzenta i każdy kod `edge_id` odnosił się do niezmiennego snapshotu. Pięć otwartych punktów opisano szczegółowo w [CORRECTIONS.pl.md §6](../CORRECTIONS.pl.md):
1. Niezależna ludzka recenzja toksykologiczna i kalibracja przyszłego `gold_set_v03`.
2. Dedykowany poziom dowodu dla roślin i ekotoksykologii (`19` wpisów `plant_algae` rozdzielonych dziś między `unclear`, `animal` i `in_vitro`).
3. Rozszerzenie rozpoznawania dawek w `missing_dose_caveat` o zapisy masowe `% (w/w)` / `% by mass` (`14/24` ostrożnych flag fail-closed).
4. Dopracowanie `3` drobnych fałszywych flag w nieblokującej odznace `descriptive_without_p_value`.
5. Ocena ostrożnego włączenia trzeciego modelu jako rozjemcy wyłącznie dla `DISPUTED -> unclear` do `CONSENSUS_AUDIT_ONLY` (nigdy auto-promocji `adverse_effect`) po zebraniu pierwszych uwag ekspertów.
