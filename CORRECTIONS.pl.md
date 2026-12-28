**Język:** [English](CORRECTIONS.md) | **Polski**

# Polityka korekt, retrakcji i zgłaszania zastrzeżeń

TraceProof traktuje każdy opublikowany wpis dowodowy jako sprawdzalny odsyłacz do źródłowej publikacji w otwartym dostępie — nigdy jako nieomylny werdykt.

## 1. Automatyczna synchronizacja retrakcji i erratów
- Przed każdym publicznym wydaniem pipeline uruchamia `recheck-retractions` wobec Europe PMC dla **wszystkich** artykułów `PASS` **bez** filtra `OPEN_ACCESS:y`, dzięki czemu wykrywamy zarówno późne retrakcje, jak i prace wycofane z otwartego dostępu.
- **Artykuły wycofane (*Retraction*) lub z notą redakcyjną o zastrzeżeniach (*Expression of Concern*):** trwale oznaczane jako `retraction_ok = 0` (`REJECT_RETRACTION_OR_TYPE`), a wszystkie pochodne wpisy są usuwane z publicznych eksportów.
- **Opublikowane korekty / errata:** automatycznie flagowane (`has_correction = true`), blokowane przed automatycznym awansem do `VERIFIED_CONSENSUS` i wyraźnie oznaczane w interfejsie Atlasu oraz eksportach CSV/JSONL.
- Znacznik czasu UTC ostatniej kontroli (`last_recheck_utc`) wyświetla się w stopce Atlasu i jest zapisany w `site/data/metadata.json`.

## 2. Zgłaszanie zastrzeżenia do wpisu dowodowego
- Każdy wpis w Atlasie, CSV i JSONL ma stabilny 16-znakowy kod szesnastkowy `edge_id` oraz gotowy, wypełniony link **Zgłoś błąd** prowadzący do formularza `.github/ISSUE_TEMPLATE/challenge-edge.yml`.
- Każdy (toksykolodzy, autorzy badań, organizacje pozarządowe, czytelnicy) może zakwestionować wpis z powodu błędnego kierunku efektu, złego przypisania substancji, braku zastrzeżeń statystycznych, cytowania z drugiej ręki, błędnego poziomu dowodu lub organizmu albo uwag licencyjnych.

## 3. Rozstrzyganie i ślad audytowy
- Potwierdzone błędy ekstrakcji lub klasyfikacji oznaczamy w bazie jako `AUDIT_REJECTED` (decyzja jest zapisana według `edge_id` i przetrwa ponowne liczenie konsensusu), usuwamy z generowanych widoków Atlasu/CSV/JSONL i wpisujemy do poniższego **Dziennika odrzuconych wpisów**.
- Powtarzalne klasy błędów przed kolejnymi wydaniami przekładamy na deterministyczne reguły walidatora i testy regresyjne.

## 4. Dziennik odrzuconych i zdegradowanych wpisów

### 4a. Odrzucone wpisy (`AUDIT_REJECTED` / usunięte przez D2 — wykluczone z publicznego Atlasu)

| Wydanie | PMCID | Lokalizacja | Substancja | Powód | Poprawka systemowa |
|---|---|---|---|---|---|
| Etap 0 / v0.1 | `PMC13723744` | `P14` | `POLY:PE` | Substancja wspomniana poza cytatem w zdaniu o biomarkerze (porównanie ADHD vs grupa kontrolna) bez wzmianki o narażeniu na PE. | Validator v1.0.0 Reguła 1 (`*_no_exposure_term`) + `AUDIT_REJECTED` |
| Etap 0 / v0.1 | `PMC10560979` | `P15` | `DTXSID8031865` (`PFOA`) | Kontrastowe zdanie o braku efektu ochronnego (*"However, neither cells exposed to PFOS nor those exposed to PFOA showed a response..."*) błędnie oznaczone jako `no_observed_effect`. | Validator v1.0.0 Reguła 2b (`contrastive_noe_caveat`) + `AUDIT_REJECTED` |
| Etap 0 / v0.1 | `PMC13287238` | `P15` | `DTXSID8031865` (`PFOA`) | Kolejne zdanie w tym samym akapicie dopowiadało *"However, this reduction was not statistically significant"*. | Validator v1.0.0 Reguła 2a (`followup_null_caveat`) + `AUDIT_REJECTED` |
| Etap 1a / v0.1 | `PMC12209754` | `P5–P7` (3 wpisy) | `PFHxS`, `PFOS` | Przegląd systematyczny błędnie oznaczony jako `article-type="research-article"` w XML PMC (cytowania z drugiej ręki). | Validator v1.0.0 filtr tytułów D2 (`REJECT_TITLE_REVIEW_RE`) — usunięto z korpusu `PASS` |
| Etap 1a / v0.1 | `PMC9320915` | `P39` (7 wpisów) | `HFPO-DA`, `PFBA`, `PFBS`, `PFHxA`, `PFHxS`, `PFNA`, `PFOS` | Wtórna reanaliza modelowania TK-RPF wcześniejszych badań na szczurach błędnie sklasyfikowana jako pierwotny eksperyment `animal / rat`. | Oznaczone `AUDIT_REJECTED` (7/7 wpisów w `P39`) |

### 4b. Zdegradowane wpisy graniczne (`CONSENSUS_AUDIT_ONLY` — zablokowane przed `VERIFIED_CONSENSUS`)

| Wydanie | PMCID | Lokalizacja | Substancja | Powód | Poprawka systemowa |
|---|---|---|---|---|---|
| Etap 1a / v0.1 | `PMC12069088` | `P41` (2 wpisy) | `PFBS`, `PFNA` | Nominalnie istotne wskaźniki ekologiczne IRR, przy których cytaty wprost podawały nieistotne `FDR-adjusted p-value: 0.33 / 0.18`. | Validator v1.0.0 Reguła 5 (`NON_SIG_ADJUSTED_STAT_RE`) — przeniesiono do `CONSENSUS_AUDIT_ONLY` (`multiplicity_caveat`) |

## 5. Cele walidacyjne dla `v0.2` (ujawnione przed wydaniem `v0.1` i wdrożone w `Validator v2.0.0`)

Aby ułatwić zewnętrzną recenzję toksykologiczną, znane ograniczenia walidatora wykryte w audytach Etapów 1a i 1b — jeszcze nieblokowane automatycznie w `v0.1` — ujawniliśmy przed publikacją, a następnie wdrożyliśmy w **`Validator v2.0.0`** (zweryfikowanym na zamrożonym `benchmarks/gold_set_v01.json` z wynikiem `0/15` FPR i na rozszerzonym `benchmarks/gold_set_v02.json` z `0/19` FPR; zamrożony snapshot `v0.1` zachowano pod tagiem Git `v0.1-preview-frozen`, a `site/` serwuje obecnie `Public Preview v0.2`):

1. **Badania obliczeniowe / `in silico` i wtórne reanalizy modelowe — *Wdrożono w `v2.0.0`*:** dodano osobny poziom `evidence_tier = "in_silico"` oraz regułę `in_silico_or_modeling` (`in silico`, `docking`, `simulation`, `model-predicted`, `reanalysis of previously published`, `TK-RPF`, `MM-PBSA`, `kcal/mol`). Automatycznie wyłapuje 7/7 wpisów TK-RPF z `PMC9320915 P39` i wyniki dokowania molekularnego (`PMC9968702`).
2. **Przypisywanie efektu mieszaniny pojedynczej substancji (sPCA / BKMR / WQS / quantile g-computation) — *Wdrożono w `v2.0.0`*:** przenosi każdy `adverse_effect` ze zdania opisującego mieszaninę ≥ 2 substancji (lub zbiorczy indeks mieszaniny) do `CONSENSUS_AUDIT_ONLY` (`mixture_component_attribution`).
3. **Prace czysto demograficzne lub wyłącznie o narażeniu wpadające do `human_observational` + `other_biological` — *Wdrożono w `v2.0.0`*:** wymaga jawnego biologicznego lub klinicznego punktu końcowego w samym cytacie po odcięciu klauzul korygujących o zmienne towarzyszące (`REJECT_MISSING_BIOLOGICAL_ENDPOINT`), co usuwa wycieki prac demograficznych i socjoekonomicznych (`PMC12982754`, `PMC12234353 P16`) bez blokowania epidemiologii uwzględniającej czynniki zakłócające.
4. **Analityczny brak wykrycia w kinetyce (`tissue_accumulation_kinetics`) — *Wdrożono w `v2.0.0`*:** oznacza niekontrolne wyniki typu *"not detected in plant material"* flagą `non_detection_not_toxicological` i blokuje automatyczny awans do `VERIFIED_CONSENSUS`.
5. **Wyniki opisowe bez testu istotności, łagodniejszy próg FDR (`q < 0.20`), szerokie CI i połączone sekcje `Results & Discussion` — *Wdrożono w `v2.0.0`*:** rozszerzono `multiplicity_caveat` (BH-FDR `q/P < 0.20` oraz `FDR > 0.05`) i `followup_null_caveat` (szerokie/nieprecyzyjne CI); dodano flagę `combined_results_discussion` oraz nieblokującą odznakę informacyjną `descriptive_without_p_value` (`INFO_ONLY_FLAGS`).
6. **Brak liczbowej dawki w eksperymentalnym `adverse_effect` — *Wdrożono w `v2.0.0`*:** rozszerzono `missing_dose_caveat` z eksperymentalnego `no_observed_effect` także na eksperymentalny `adverse_effect` (z wyrażeniami regularnymi zabezpieczonymi przed ReDoS i obsługą wykładników ujemnych).
7. **Neutralne nazewnictwo chemiczne — *Wdrożono w rendererze `v0.2`*:** TraceProof nie przypisuje substancji do producentów. Powszechne w literaturze skróty (jak `F-53B` czy `GenX`) pozostają wyłącznie w aliasach wyszukiwania i dosłownych cytatach z prac; wyświetlane etykiety w Atlasie `v0.2` nie zawierają już nawiasowych aliasów (`6:2 Cl-PFESA`, `8:2 Cl-PFESA`, `PFMOPrA`), przy zachowaniu snapshotu `v0.1` pod tagiem Git `v0.1-preview-frozen`.

## 6. Znane otwarte punkty na `v2.1` (ujawnione dla `Public Preview v0.2`)

`Validator v2.0.0` jest celowo zamrożony dla `Public Preview v0.2`, aby zewnętrzni toksykolodzy mogli ocenić stabilne, w pełni odtwarzalne wydanie. Poniżej jawnie opisujemy pięć znanych ograniczeń zaplanowanych do rozwiązania w `v2.1` (Etap 2b) po zebraniu pierwszych uwag ekspertów:

1. **Brak zewnętrznej recenzji toksykologicznej (audyty z udziałem AI, zbiory regresyjne *in-sample* i górne granice 95% CI):** zarówno `benchmarks/gold_set_v01.json` (`n = 94`, *in-sample* dla `Validator v2.0.0`, który rozwijano właśnie pod domknięcie jego 6 znanych błędów; dla `0/15` FPR górna granica 95% CI Wilsona wynosi **`20,4%`**), jak i `benchmarks/gold_set_v02.json` (`n = 116`, częściowo *in-sample* w zakresie `22` nowych rekordów Etapu 2a+; dla `0/19` FPR górna granica 95% CI Wilsona wynosi **`16,8%`**) to zestawy regresyjne przygotowane z udziałem AI, a nie estymaty skuteczności na nowych danych. Również audyt próbki prac z białych plam G4 Etapu 2a+ (`n = 25`: `22/25` `STRICT_OK`, `0/25` `HARD_ERROR`) wykonano z udziałem AI, a górna granica 95% CI Wilsona wynosi **`13,3%`** — nie oznacza to zerowego poziomu błędów w całym zbiorze. Zewnętrzna recenzja ludzka rusza wraz z 25-krawędziowym Pakietem recenzenta wydawanym razem z `v0.2`.
2. **Brak osobnego poziomu dowodu `plant`/`ecotoxicity` w zamrożonym schemacie `v0.2`:** spośród `19` wpisów konsensusu z `organism_group="plant_algae"` w `v0.2` badania roślin lądowych i glonów rozkładają się na `7` wpisów z `evidence_tier="unclear"` (`PMC12147067` i `PMC13366829`, w tym `4 VERIFIED_CONSENSUS` i `1` wpis enzymu glebowego w `CONSENSUS_AUDIT_ONLY`), `8` wpisów z `evidence_tier="animal"` (`PMC13259241`, wszystkie w `CONSENSUS_AUDIT_ONLY`) oraz `4` wpisy `in_vitro` dla *Chlorella vulgaris* (`PMC13308118`). Dodanie osobnego poziomu dla roślin i ekotoksykologii odłożyliśmy na `v2.1` do czasu recenzji schematu.
3. **Zbyt ostrożne flagowanie (fail-closed) w `missing_dose_caveat` dla dawek `% (w/w)` / `% by mass`:** z `24` wpisów konsensusu z flagą `missing_dose_caveat` w `v0.2` **`14/24`** to ostrożne oznaczenia na masowych stężeniach procentowych mikroplastiku (`% w/w`, `% by mass`), jednostkach z łącznikiem (`100-μM`) lub pustych nawiasach po ekstrakcji. Bezpieczne rozszerzenie wzorca dawek zaplanowano na `v2.1`.
4. **Drobne fałszywe trafienia w `descriptive_without_p_value` (*Brak wartości p w cytacie*):** nieblokująca odznaka informacyjna pojawia się na `171/375` (`45,6%`) wpisach konsensusu (`111/254` `VERIFIED_CONSENSUS`), gdy w samym cytowanym zdaniu brak jawnej wartości `p` (co nie oznacza jej braku w całym artykule). **`3` znane fałszywe trafienia** przy poprawnym zapisie statystycznym poprawimy w `v2.1`.
5. **Trzeci model jako rozjemca (`glimmer-30b` `medium`) odłożony na Etap 2b (`CONDITIONAL GO`):** ponowny test `glimmer-30b` na `reasoning_effort="medium"` poprawił bezpieczeństwo i szybkość względem `"low"`, ale niezależna recenzja utrzymała warunek `CONDITIONAL GO` (zakaz automatycznego awansu `2-of-3 -> adverse_effect`, wymóg jawnego stanu `THREE_WAY_DISAGREEMENT` i trzech dodatkowych reguł ostrożności). `Public Preview v0.2` pozostaje więc w 100% oparty na niezależnej zgodzie 2 modeli, a ostrożne włączenie trzeciego modelu odłożyliśmy na Etap 2b.
