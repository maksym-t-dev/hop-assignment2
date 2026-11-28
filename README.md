# Optimalizácia umiestnenia súčiastok na plechy do pece (HOP — Zadanie č. 3)

**Predmet:** Heuristické optimalizačné postupy (FEI TUKE, Inteligentné systémy)  
**Autori:** Roman Derkach, Roman Didyk, Maksym Tropnikov  
**Aktuálna dokumentácia:** tento README opisuje aktuálny kód a reprodukovateľné výsledky. Súbor `Documentation_HOP.pdf` zachytáva staršiu verziu projektu a jeho porovnanie 2D/3D už nie je aktuálne.

---

## O projekte

Projekt rieši 2D balenie obdĺžnikových pôdorysov s výberom 3D orientácie súčiastok na plechy ($500 \times 500\text{ cm}$, max. $200\text{ kg}$). Nejde o priestorové stohovanie. Cieľom je znížiť počet plechov pri dodržaní izolačných zón (5 cm pri okraji, 10 cm medzi súčiastkami) a časových skupín. Dĺžka vypaľovania ani výška pece nie sú v zadaní určené a nemodelujú sa.

---

## Požiadavky

* **Python:** 3.10 alebo novší (pre beh `main.py` sa používa čistý Python bez nutnosti inštalovať ďalšie knižnice).
* **Testovanie (voliteľné):** `pytest`

---

## Návod na spustenie

### 1. Spustenie hlavnej optimalizácie
Skript automaticky načíta oficiálny priemyselný dataset `data/a2v3.csv`, porovná 3D Optimalizátor s referenčným algoritmom Baseline a vygeneruje výstupné CSV súbory:

```bash
python3 main.py
```

### 2. Spustenie na vzorovom datasete
Cestu k vstupnému súboru je možné zadať ako parameter príkazového riadka:

```bash
python3 main.py data/sample_orders.csv
```

### 3. Spustenie automatizovaných testov

```bash
python3 -m venv .venv
.venv/bin/python -m pip install 'pytest>=8,<10'
.venv/bin/python -m pytest tests/ -v
```

---

## Výstupné súbory

Po dokončení behu skriptu sa v koreňovom adresári vytvoria:
* `output_optimized.csv` – optimalizované rozloženie súčiastok (5 stĺpcov podľa zadania: `tray_id,part_name,order_time,x,y`),
* `output_baseline.csv` – referenčné rozloženie súčiastok algoritmom Baseline.

CSV sa zapisujú do aktuálneho pracovného adresára, bez hlavičky, s jedným riadkom na fyzický kus. Export sa vykoná až po úspešnej validácii oboch výsledkov. Chybné vstupy alebo neumiestnené kusy sa uvedú v chybovom hlásení/reportoch; výsledok sa neoznačí ako kompletný.

## Vstup a časové skupiny

Vstup má päť stĺpcov, voliteľne so známou hlavičkou:

```csv
MR-009,40x30x10,8,4,2025-09-16 01:40:17
```

Poradie: názov, rozmery v cm, hmotnosť jedného kusu v kg, počet kusov, čas objednávky. Rozmery a hmotnosť musia byť kladné a konečné, počet kladné celé číslo. Neplatný riadok vrátane prvého dátového riadka vyvolá chybu s číslom riadka. UTF-8 BOM je podporovaný.

Počet sa rozvinie na samostatné kusy s jedinečným interným ID. Historický kľúč `order_id` v interných slovníkoch označuje ID fyzického kusu, nie spoločné ID objednávky. Objednávku identifikuje pôvodný čas, ktorý sa nemení. Skupiny sú `(dátum, AM/PM)`: poludnie 12:00:00 patrí do PM, polnoc začína nový deň. Každá skupina má samostatné plechy číslované od 1.

## Použité algoritmy

### Referenčný chronologický algoritmus

Shelf First-Fit ukladá súčiastky podľa času objednávky do prvého vhodného riadku aktuálneho plechu, prípadne vytvorí nový riadok. Ak ďalší kus nemožno umiestniť, otvorí nový plech a k starému sa nevracia. Oba porovnávané algoritmy môžu použiť všetky tri podstavy aj otočenie o 90°. Voliteľný 2D režim zostáva dostupný v API iba na experimenty.

### Optimalizátor

Pre každú časovú skupinu sa vykoná päť deterministických behov: vstupné poradie, klesajúca plocha najmenšej podstavy, klesajúca hmotnosť, klesajúci najväčší rozmer a chronologické poradie. Štandardná vstupná príprava zoraďuje vstupné poradie podľa najväčšej plochy steny.

V každom behu sa vyberie najmenší vhodný voľný obdĺžnik. Pri skúšaní miesta sa preveria tri podstavy a ich otočenia; z vhodných možností sa vyberie najmenšia plocha podstavy. Izolácia sa rezervuje zväčšením šírky a dĺžky o 10 cm; súradnice samotného kusu sú o 5 cm posunuté od rohu rezervovanej oblasti.

Po vložení sa voľný obdĺžnik gilotínovo rozdelí na neprekrývajúcu sa pravú a spodnú oblasť. Neumiestniteľný kus sa preskočí, aby sa dali skúsiť menšie/ľahšie kusy na tom istom plechu. Nový plech sa otvorí až po prechode zvyšných kusov.

Vyberie sa beh s najmenším počtom plechov. Adaptér navyše porovná výsledok každej skupiny s validnou chronologickou 3D shelf alternatívou; ak má alternatíva menej plechov, použije ju. Preto optimalizátor na rovnakých prípustných vstupoch nepoužije viac plechov než tento referenčný algoritmus. Nejde o MaxRects ani exaktný optimalizačný solver. Globálny optimálny výsledok sa všeobecne negarantuje, pretože poradie a delenie voľného priestoru sú heuristické.

## Validácia a metriky

Validátor kontroluje hranice, 5 cm okraj, 10 cm rozostupy, hmotnosť, orientácie, časové skupiny, duplicity, chýbajúce kusy a konečnosť súradníc. Rozmery pôvodnej súčiastky sa uchovávajú oddelene od orientácie umiestnenia.

- Využitie plochy = súčet plôch pôdorysov **bez izolácie** / (počet plechov × 250000) × 100 %.
- Využitie nosnosti = celková hmotnosť / (počet plechov × 200) × 100 %.
- Úspora plechov = (referenčný počet − optimalizovaný počet) / referenčný počet × 100 %.
- Rozdiel využitia plochy a nosnosti sa uvádza v percentuálnych bodoch (`pp`).

Dolná hranica počtu plechov sa počíta pre každú zmenu ako maximum zo zaokrúhlenej celkovej hmotnosti / 200 a súčtu najmenších pôdorysov / 250000; hranice sa sčítajú. Izoláciu a geometrické straty táto hranica ignoruje, preto nemusí byť dosiahnuteľná. Zhoda validného výsledku s hranicou však dokazuje minimálny počet plechov pre konkrétne dáta. Neprípustné kusy musia byť najprv vyriešené, inak hranica nie je dôkazom existencie riešenia.

Menšie pôdorysy môžu znížiť percento obsadenej plochy aj pri nižšom počte plechov. Preto sa interpretujú všetky metriky spolu; väčšia podstava sa nevyberá iba kvôli vyššiemu percentu.

## Reprodukovateľné experimenty

```bash
python3 benchmark.py
# alebo vlastný vstup:
python3 benchmark.py data/sample_orders.csv
```

Syntetické profily používajú seed 42 a po 120 kusov. Geometrický profil používa kocky s nízkou hmotnosťou, takže porovnanie netvorí iba efekt otočenia na menšiu podstavu. Čísla nižšie predstavujú nameraný počet plechov, nie garanciu pre iné vstupy.

| Dáta | Kusy | Baseline 3D | Optimalizátor | Dolná hranica | Úspora | Plocha baseline / optimalizátor |
|---|---:|---:|---:|---:|---:|---:|
| a2v3.csv | 2329 | 91 | 89 | 89 | 2,20 % | 2,47 / 2,52 % |
| geometry | 120 | 31 | 20 | 14 | 35,48 % | 43,98 / 68,17 % |
| weight | 120 | 65 | 52 | 51 | 20,00 % | 0,31 / 0,39 % |
| mixed | 120 | 22 | 20 | 20 | 9,09 % | 27,62 / 30,38 % |

Všetky uvedené výsledky boli overené validátorom bez porušení a bez neumiestnených kusov. Čas behu závisí od počítača a nie je časom vypaľovania.

## Štruktúra a hranice riešenia

`input/` načítava a pripravuje dáta, `optimizer/` rieši heuristické balenie a adaptáciu modelov, `baseline/` obsahuje referenčný algoritmus, `common/` modely a konštanty, `validation/` overuje riešenie a `output/` exportuje CSV a metriky. `main.py` spája celý postup, `benchmark.py` opakuje experimenty a `tests/` obsahuje regresné a integračné testy vrátane skutočného CLI exportu.

Testy pokrývajú aj poludnie a polnoc, expanziu množstva, neplatný prvý riadok, NaN/nekonečno, duplicitné ID, izoláciu, hmotnosť a porovnanie na viacerých deterministických náhodných vstupoch. Runtime nevyžaduje externé knižnice; pytest je iba vývojová závislosť.
