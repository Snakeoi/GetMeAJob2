# GetMeAJob

Lokalna aplikacja okienkowa na Windows i macOS do zbierania i oceniania ofert pracy. Aplikacja zapisuje dane i CV w `%LOCALAPPDATA%\GetMeAJob` na Windows lub `~/Library/Application Support/GetMeAJob` na macOS. Katalog można zmienić przez `GETMEAJOB_DATA_DIR`. Ocena przez Codex przekazuje fakty z CV i treść oferty do usługi modelu.

## Uruchomienie

Po instalacji kliknij dwukrotnie `Uruchom GetMeAJob.cmd` na Windows lub `Uruchom GetMeAJob.command` na macOS. Do oceny ofert i analizy CV potrzebny jest zalogowany Codex.

Pierwsza instalacja wymaga Pythona 3.12 lub nowszego oraz Node.js z npm. Środowisko `.venv` utwórz osobno na każdym systemie.

### Windows (PowerShell, Python 3.13)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m getmeajob
```

### macOS

```bash
python3 -m venv .venv
./.venv/bin/pip install -e '.[test]'
cd frontend && npm ci && npm run build && cd ..
./.venv/bin/python -m getmeajob
```

Na obu systemach dodaj `--web` do polecenia uruchamiającego moduł, aby otworzyć panel pod adresem `http://127.0.0.1:5757`.

## Użycie

1. Przy pierwszym uruchomieniu otwórz `Ustawienia`: dodaj własne CV, wyciągnij i sprawdź fakty, a następnie zapisz stanowiska, dopuszczalne tryby i lokalizacje pracy, formy zatrudnienia oraz minimalne wynagrodzenie. Bez stanowisk aplikacja nie pobierze ofert; bez faktów z CV nie uruchomi oceny. Na tym komputerze wcześniej zapisane CV i ustawienia pozostają dostępne. Każda osobna instalacja zaczyna z pustym profilem kandydata i poszukiwania.
2. `Pobierz oferty` otwiera wybór serwisów: RocketJobs, JustJoinIT, Pracuj.pl, No Fluff Jobs, Bulldogjob i SOLID.Jobs. Zaznacz co najmniej jeden; synchronizacja przeszuka tylko wybrane. Możesz też dodać bezpośredni link z jednego z tych serwisów. Pracuj.pl czasem chroni zwykłe żądania przez Cloudflare; wtedy aplikacja korzysta z tekstowego podglądu publicznej strony, przekazując wyłącznie URL oferty — bez CV i danych kandydata.
3. Widok `Oferty` zawiera tylko pozycje bez oceny. `Oceń nieocenione oferty` uruchamia jedną operację dla tych pozycji. Dwie oferty są analizowane równolegle, a pasek u góry pokazuje liczbę ukończonych ocen i czas pracy; błąd jednej pozycji nie zatrzymuje kolejki. Oceny nieaktualne można ponowić zbiorczo w `Do sprawdzenia`. Ocena zawiera uzasadnienie, powiązania wymagań z CV, luki oraz niewiadome. Gdy ustawisz próg wynagrodzenia, oferta bez potwierdzonej kwoty nie dostanie automatycznie rekomendacji „aplikuj”.
4. W `Do sprawdzenia` otwórz oryginalną ofertę, przejrzyj ocenę i dopiero wtedy kliknij `Zatwierdź`. Odrzucone oferty pozostają dostępne w osobnym widoku.
5. W nowym zadaniu Codex otwartym dla tego projektu możesz poprosić: „Zaaplikuj przez przeglądarkę na zatwierdzone oferty z GetMeAJob. Użyj lokalnego MCP. Jeśli formularz wymaga informacji nieobecnych w CV, zatrzymaj się i zapytaj mnie. Oznacz jako wysłane dopiero po rzeczywistym wysłaniu.” Notatka z potwierdzeniem jest opcjonalna.

Otwórz w Codex główny katalog repozytorium i oznacz projekt jako zaufany. Konfiguracja `.codex/config.toml` używa polecenia `python3` z PATH do uruchomienia `start_mcp.py`, który wybiera interpreter z lokalnego `.venv`. Na Windows sprawdź, czy `python3 -V` wyświetla wersję Pythona. Po zmianie konfiguracji otwórz nowe zadanie Codex. Polecenie `codex mcp list` powinno pokazać `getmeajob` jako włączony.

W `Ustawienia → Preferencje aplikowania` zapisz instrukcje, stałe odpowiedzi i osobne ścieżki CV PL i EN. Dane są przechowywane w lokalnej bazie. MCP udostępnia odczyt przez `get_application_preferences` i edycję na polecenie właściciela przez `update_application_preferences`. `get_approved_applications` dobiera CV do wykrytego języka opisu. Jeśli brak odpowiedniej ścieżki lub język jest mieszany albo nieustalony, pakiet zawiera główne CV z ustawień.

## Weryfikacja

```bash
./.venv/bin/python -m pytest -q
cd frontend && npm run build
```

Na Windows testy uruchom przez `.\.venv\Scripts\python.exe -m pytest -q`. Aplikacja sprawdza kolejno ścieżkę przekazaną przez Codex Desktop, `codex.exe` w PATH, pakiet OpenAI.Codex z Microsoft Store oraz `codex.cmd` w PATH. Na macOS preferuje CLI dołączony do ChatGPT lub Codex w `/Applications`. Na końcu próbuje polecenia `codex`. Na obu systemach własna ścieżka w `GETMEAJOB_CODEX_EXECUTABLE` ma pierwszeństwo.

Model oceny można zmienić przez `GETMEAJOB_CODEX_MODEL`; bez tej zmiennej model wybiera Codex CLI według swojego domyślnego ustawienia (bez wczytywania konfiguracji użytkownika). Integracja z LM Studio/Bionic, automatyczne uruchamianie sesji aplikacyjnej z okna, harmonogram synchronizacji, wykrywanie wygasłych ofert i pakiet `.app` są kolejnymi przyrostami. JustJoinIT po jednym kliknięciu pobiera wszystkie pasujące oferty w kolejnych partiach do 300, z opóźnieniem między żądaniami. Trwale zapisany postęp pozwala wznowić pobieranie po przerwaniu. Pracuj.pl pobiera domyślnie do 80 kandydatów z dwóch stron wyników, aby nie obciążać serwisów.

### No Fluff Jobs

Konektor czyta publiczne strony HTML i osadzone w nich dane ofert, respektując robots.txt. Nie korzysta z prywatnego API ani logowania. Wyszukiwanie używa stanowisk z ustawień (kwalifikatory takie jak „z Vue” sprawdza wspólny filtr po pobraniu szczegółów). Domyślne limity to 3 strony i 60 kandydatów na stanowisko, z przerwą 0,5 s między żądaniami. Raport synchronizacji zawiera liczbę stron, kandydatów i błędów szczegółów. Oferty powtarzające się między stronami i frazami są pobierane raz.

Stawki godzinowe i dzienne pozostają w oryginalnej jednostce i walucie. Przy kilku formach zatrudnienia osobne widełki są zachowane w opisie; wspólne pole wynagrodzenia pozostaje nieokreślone, ponieważ model przechowuje jedną stawkę. Nie jest to pełne pokrycie wszystkich wyników portalu ani deduplikacja między różnymi portalami.

### Bulldogjob i SOLID.Jobs

Oba konektory korzystają z publicznych map ofert, sprawdzają robots.txt i pobierają maksymalnie 150 najnowszych kandydatów pasujących nazwą roli. Szczegóły pochodzą z publicznych stron ofert. Konektor Bulldogjob używa dostępnej oficjalnej domeny `bulldogjob.com`; linki z `bulldogjob.pl` przy imporcie są zamieniane na odpowiadający im adres `.com`. Raport pokazuje liczbę pozycji na mapie, kandydatów i błędów szczegółów. Stawki o różnych umowach pozostają osobno w opisie, bez łączenia w jedną kwotę.

theprotocol.it nie jest jeszcze dostępny jako źródło synchronizacji: mapa ofert i strony ogłoszeń zwracają ochronę Cloudflare dla lokalnego klienta HTTP, również przez publiczny podgląd tekstowy. Zarejestrowanie takiego konektora dawałoby obecnie wyłącznie błędy synchronizacji.
