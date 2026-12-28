**Język:** [English](BRIEF-EN.md) | **Polski**

# Otwarty Atlas Dowodów: zamienniki PFAS i mikroplastik

> **W skrócie:** Budujemy bezpłatny, otwarty i sprawdzalny katalog wyników badań naukowych o wpływie na zdrowie i środowisko **nowych zamienników PFAS** (substytutów tzw. „wiecznych chemikaliów”) oraz **mikroplastiku i nanoplastiku**. Każdy wpis opiera się na dosłownym cytacie z sekcji `Results` publikacji w otwartym dostępie — wraz z gatunkiem, dawką, poziomem dowodu i bezpośrednim linkiem do artykułu źródłowego — nigdy na streszczeniu napisanym przez AI.

---

## Czym się zajmujemy

Gdy urzędy ograniczają dobrze przebadane toksyczne chemikalia, takie jak PFOA czy PFOS, producenci często sięgają po młodsze, słabiej zbadane substytuty (np. HFPO-DA, 6:2 Cl-PFESA, 6:2 FTS lub C6O4). Równolegle szybko rośnie liczba badań nad mikroplastikiem i nanoplastikiem w wodzie, żywności i ludzkich tkankach.

Nowe publikacje pojawiają się szybciej, niż jakikolwiek zespół ludzi jest w stanie je ręcznie przeczytać i uporządkować. Naszym celem jest zamiana tego rozproszonego strumienia otwartych prac w **przejrzystą, klikalną mapę zweryfikowanych wyników** — bezpłatnie dostępną dla naukowców, organizacji pozarządowych, dziennikarzy, inżynierów i opinii publicznej.

---

## Co budujemy i jak to działa

Zamiast ufać streszczeniu jednego chatbota, nasz system oddziela **czytanie artykułów** od **twardej weryfikacji**:

1. **Wyłącznie źródła na otwartych licencjach.** Pobieramy pełne teksty wyłącznie na otwartych licencjach (CC-BY / CC0) z bazy Europe PMC. Prace wycofane (retrakcje) usuwamy automatycznie, a opublikowane poprawki (errata) wyraźnie oznaczamy.
2. **Wyłącznie wyniki własne badania.** System pomija sekcje `Introduction` i `Discussion`, gdzie autorzy często powtarzają wnioski z innych prac. Zbieramy wyłącznie własne obserwacje z danego eksperymentu lub badania populacyjnego.
3. **Niezależna weryfikacja przez dwa modele AI.** W fazie pilotażu każdą publikację czytają osobno dwa różne otwarte modele językowe uruchamiane lokalnie na jednym domowym komputerze z kartą graficzną — żaden z nich nie widzi odpowiedzi drugiego.
4. **Sprawdzanie znak po znaku bez udziału AI.** Zwykły kod weryfikuje, czy każdy cytat naprawdę istnieje w tym brzmieniu w artykule źródłowym, dotyczy wskazanej substancji i czy oba modele doszły do tego samego wniosku. Obserwacja jednego modelu nigdy nie trafia do potwierdzonego zbioru.
5. **Zakaz etykiety „bezpieczny” (`no_observed_effect != safe`).** System nigdy nie oznacza żadnej substancji ani polimeru jako „bezpiecznych”. Zapisuje wyłącznie to, co faktycznie pokazał cytowany test: efekt szkodliwy, brak zaobserwowanego efektu w tym konkretnym teście i dawce, wynik niejednoznaczny albo brak danych.

---

## Dlaczego to jest przydatne

- **Odsłania zjawisko „zamiany siekierki na kijek” (*regrettable substitutions*).** Osobny widok zestawia badania, w których nowy zamiennik przebadano **ramię w ramię** z klasyczną, ograniczaną substancją (np. PFOA lub PFOS) w tym samym eksperymencie — to najuczciwszy punkt odniesienia.
- **Koniec mieszania probówki z badaniem na ludziach.** W mediach łatwo wrzucić do jednego worka test komórkowy w wysokiej dawce i badanie populacyjne ludzi. Każdy wpis wyraźnie rozdziela poziom dowodu (komórki / zwierzęta / ludzie) i zachowuje oryginalną dawkę.
- **Pokazuje „białe plamy” w wiedzy.** Zero wyników w tabeli nie oznacza, że substancja jest nieszkodliwa — oznacza brak danych. Osobny widok jawnie wylicza zamienniki, dla których wciąż nie ma potwierdzonych badań na ludziach.
- **Oszczędza tygodnie ręcznego przeglądania literatury.** Zamiast otwierać setki PDF-ów, badacz lub dziennikarz może w kilka minut przejrzeć klikalną macierz Substancja × Obszar wpływu i jednym kliknięciem przejść do dokładnego cytatu w Europe PMC.

---

## Jak TraceProof uzupełnia istniejące narzędzia

W tym obszarze działa już kilka uznanych zasobów — każdy z nich pełni jednak inną rolę:

- **Bazy regulacyjne (np. amerykański EPA CompTox, unijne ECHA i EFSA):** wiarygodne źródła referencyjne do formalnej oceny zagrożeń i ryzyka, związane z wieloletnim cyklem procedur urzędowych.
- **Komercyjne platformy wyszukiwania literatury:** szerokie narzędzia do szybkiego przeszukiwania i podsumowywania literatury płatnej i otwartej — tworzone pod szybkie wyszukiwanie, a nie pod weryfikowane kodem otwarte bazy dowodów.
- **Listy eksperckie organizacji pozarządowych (np. ChemSec SIN List):** cenne zestawienia priorytetowych substancji oparte na wiedzy ekspertów.

**Co wyróżnia TraceProof:**
- **Zero streszczeń pisanych przez AI** — każdy wpis prowadzi do sprawdzonego znak po znaku, dosłownego cytatu z sekcji `Results`, z pełnym wskazaniem autorów (CC-BY/CC0) i linkiem do oryginału.
- **Niezależna zgoda dwóch modeli**, stawiająca trafność ponad kompletność (do bazy trafiają wyłącznie ustalenia potwierdzone osobno przez dwie rodziny otwartych modeli).
- **Osobny widok „Zamiennik vs Klasyk”** oraz jawny wykaz **białych plam w otwartym dostępie**, zestawiony z całkowitą liczbą publikacji w Europe PMC (dla wszystkich licencji).
- **100% otwarty kod (MIT) i otwarte dane (CC-BY 4.0)**, udostępniane jako działający offline statyczny Atlas HTML ze ścisłą polityką CSP, pełny plik JSONL oraz tabele CSV zabezpieczone przed wstrzykiwaniem formuł.
- **Neutralne nazewnictwo chemiczne:** zero przypisań do producentów; substancje indeksujemy po nazwie chemicznej, kodzie EPA DTXSID i numerze CAS (powszechne skróty z literatury występują tylko w aliasach wyszukiwania i dosłownych cytatach).

---

## Motywacja i model finansowania

Projekt jest **niezależną inicjatywą open-science prowadzoną pro bono**. Wierzymy, że badania finansowane z publicznych pieniędzy nie powinny ginąć w tysiącach specjalistycznych artykułów, a debata o chemikaliach i tworzywach sztucznych zasługuje na sprawdzalne fakty zamiast paniki lub bagatelizowania.

**Zasady finansowania i niezależności:**
- **100% otwarty dostęp na zawsze** — bez paywalli, bez kryptowalut i tokenów oraz bez sieci reklam programatycznych (które podważają wiarygodność naukową).
- **Brak inwestorów kapitałowych (VC)**, którzy mogliby wywierać presję na zamykanie danych albo sprzedaż dostępu producentom chemikaliów.
- **Wyłącznie przejrzyste finansowanie infrastruktury:** hosting, serwery i moc obliczeniową dla silniejszych modeli planujemy finansować wyłącznie z **grantów open-science, dobrowolnych darowizn społeczności oraz jawnie oznaczonych sponsorów technologicznych/infrastrukturalnych** przy twardej **polityce braku konfliktu interesów** (zero środków od producentów chemikaliów, tworzyw sztucznych i grup lobbingowych oraz zero wpływu na wyniki).

---

## Komu i jak to pomaga

| Odbiorca | Praktyczna korzyść |
|---|---|
| **Toksykolodzy i badacze** | Szybki przegląd i selekcja nowej literatury oraz jasna mapa białych plam pokazująca, gdzie najpilniej brakuje badań na ludziach. |
| **Organizacje pozarządowe (NGO)** | Gotowe do audytu tabele z dosłownymi cytatami i linkami źródłowymi do konsultacji publicznych i raportów — odporne na zarzut „halucynacji AI”. |
| **Dziennikarze naukowi i śledczy** | Natychmiastowe sprawdzenie, czy głośna teza o zamienniku PFAS lub mikroplastiku pochodzi z badania na ludziach, czy z pojedynczego testu in vitro. |
| **Inżynierowie materiałowi i odpowiedzialne firmy** | Wczesny sygnał ostrzegawczy przed wdrożeniem substytutu, który za kilka lat może zostać ograniczony z tych samych powodów co stare PFAS. |
| **Regulatorzy i decydenci** | Uporządkowany indeks najnowszych otwartych badań ułatwiający typowanie grup substancji do formalnej oceny ryzyka. |
| **Zwykli ludzie (konsumenci, rodzice)** | Pośrednio: szybsze wycofywanie problematycznych zamienników z opakowań żywności, naczyń, odzieży i codziennych produktów oraz mniej dezinformacji. Bezpośrednio: przejrzyste miejsce, gdzie można sprawdzić, co nauka dziś wie — a czego jeszcze nie wie — bez paniki i bez greenwashingu. |

---

## Gdzie jesteśmy dzisiaj i co dalej

### Stan obecny (`Public Preview v0.2`)
Działając lokalnie bez kosztów chmury (0 zł), system przesiał **1 049 otwartych artykułów** z Europe PMC (`CC-BY` / `CC0`, `SRC:MED`), wyłaniając **706 pierwotnych prac badawczych (`PASS`)**, które niezależnie przeczytały dwie rodziny otwartych modeli językowych (`705` sparowanych; `1 411/1 412` = `99,93%` ukończonych przebiegów ekstrakcji łącznie dla obu modeli — miara kompletności przebiegów, nie trafności).

Niezależna zgodność dwóch modeli jest świadomie rygorystyczna: z **3 092** wstępnych kandydatów (`2 646 SINGLE_MODEL`, `71 DISPUTED`, `375` potwierdzonych w konsensusie; plus `10` rekordów `AUDIT_REJECTED` wykluczonych z widoków publicznych) zgodność obu modeli osiągnęło ok. **12,1%** — stawiamy precyzję ponad pełne pokrycie literatury. **TraceProof Public Preview v0.2** (`Validator v2.0.0`) obejmuje **375 potwierdzonych wpisów konsensusu** (`254 VERIFIED_CONSENSUS` + `121 CONSENSUS_AUDIT_ONLY`) oraz `71 DISPUTED` w **124 niezależnych badaniach dla 31 substancji**, w tym **23 bezpośrednie porównania *head-to-head* Zamiennik vs klasyczny PFAS** (nowo odblokowane `TFA`, `PFHpS` i `POLY:PVC` w `VERIFIED_CONSENSUS`, a także `PFMOBA` i `POLY:TWP` utrzymane w `CONSENSUS_AUDIT_ONLY` z powodu opublikowanych erratów, przy spadku udziału `Polystyrene (PS)` z `19,3%` do `16,0%`). Każdy potwierdzony wpis zawiera sprawdzony znak po znaku dosłowny cytat z sekcji `Results`, natomiast pola strukturalne (`dose_a`, `direction`, `evidence_tier`, `organism_group`, `endpoint_category`) odczytuje AI i wymagają one weryfikacji przez człowieka.

- **Jakość i jawne ograniczenia:**
  - **Zbiorcze audyty z udziałem AI (`n = 110` promowanych wpisów z połączonych Etapów 0, 1a i 2a+ oraz różnych wersji walidatora; wynik opisowy, nie estymata dla samego zbioru `v0.2`):** **104/110 (`94,5%`, 95% przedział ufności Wilsona `88,6%–97,5%`)** oceniono jako `STRICT_OK` lub `BORDERLINE` (`87/110 = 79,1%` `STRICT_OK`), przy `0` etykiet „safe”, `0` retrakcji w `recheck-retractions` (`2026-12-26`) i `0` wycieków przeglądów systematycznych po zaostrzeniu filtra tytułów D2.
  - **Audyt próbki nowych prac uzupełniających białe plamy (Etap 2a+, G4, `n = 25`, z udziałem AI):** **22/25 (`88,0%`)** `STRICT_OK`, **25/25 (`100,0%`)** `OK+BORDERLINE` oraz **0/25 (`0,0%`)** `HARD_ERROR`. Ponieważ próba liczy `n = 25` i wykonano ją z udziałem AI, **górna granica 95% przedziału ufności Wilsona dla twardych błędów wynosi `13,3%`** — nie oznacza to zerowego poziomu błędów w całym zbiorze.
  - **Deterministyczne testy regresyjne CI (0 s GPU):** Oba zbiory kontrolne (Gold Set) przygotowano z udziałem AI, a `Gold Set v0.1` jest zbiorem *in-sample* dla `Validator v2.0.0` (rozwijanego właśnie pod domknięcie jego 6 znanych błędów) — to **testy regresyjne, a nie miara skuteczności na nowych danych**. Na zamrożonym **94-rekordowym `Gold Set v0.1`** `Validator v2.0.0` zamknął wszystkie 6/6 celów `v0.1`, obniżając ogólny odsetek fałszywych trafień (FPR) z **`7/15 (46,7%)` do `0/15 (0,0%)`** (górna granica 95% CI Wilsona **`20,4%`**; `58/58 = 100,0%` precyzji `VERIFIED`, `18/18 = 100%` wykrywalności pułapek). Na rozszerzonym **116-rekordowym `Gold Set v0.2`** (częściowo *in-sample* w zakresie 22 nowych rekordów Etapu 2a+, czekającym na ocenę niezależnych toksykologów) precyzja `VERIFIED` wynosi **64/64 (`100,0%`)**, wykrywalność pułapek **36/36 (`100,0%`)**, a negatywny FPR **0/19 (`0,0%`)** (górna granica 95% CI Wilsona **`16,8%`**). Pozostałe otwarte punkty zaplanowane na `v2.1` (m.in. osobny poziom dowodu dla roślin i ekotoksykologii oraz ostrożne flagowanie dawek `% w/w`) opisano w [CORRECTIONS.pl.md §6](../CORRECTIONS.pl.md) ([EN](../CORRECTIONS.md)).

### Kolejne kroki
1. **Etap 2a-release (teraz) — zewnętrzna recenzja toksykologiczna `Public Preview v0.2`:** publikacja `Public Preview v0.2` (zamrożony `Validator v2.0.0`) z archiwum DOI na Zenodo `v0.2`, przekazanie 25-krawędziowego Pakietu recenzenta (~30–40 min) niezależnym toksykologom, autorom badań, NGO i dziennikarzom naukowym oraz zbieranie uwag przez przycisk *„Zgłoś błąd”*.
2. **Etap 2b (po pierwszych uwagach ekspertów) — `Validator v2.1`, trzeci model rozjemczy i sieć wolontariuszy:** wdrożenie uwag toksykologów w `v2.1` (poziom dla roślin i ekotoksykologii, wzorce dawek `% w/w`, drobne poprawki odznak informacyjnych), ostrożne włączenie przetestowanego trzeciego modelu jako rozjemcy (`glimmer-30b` `medium`, obecnie status `CONDITIONAL GO` — wyłącznie dla przypadków `DISPUTED -> unclear` kierowanych do `CONSENSUS_AUDIT_ONLY`, nigdy automatycznie nie promujący `adverse_effect`) oraz otwarcie lekkiej sieci wolontariuszy przy zachowaniu w 100% deterministycznej weryfikacji cytatów po stronie serwera.
