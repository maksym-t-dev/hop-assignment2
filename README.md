# Optimalizácia umiestnenia súčiastok na plechy do pece (HOP — Zadanie č. 3)

**Predmet:** Heuristické optimalizačné postupy (FEI TUKE, Inteligentné systémy)  
**Autori:** Roman Derkach, Roman Didyk, Maksym Tropnikov  
**Kompletná dokumentácia:** Podrobná technická dokumentácia projektu je spracovaná v súbore [Documentation_HOP.pdf](Documentation_HOP.pdf).

---

## O projekte

Projekt rieši priemyselnú úlohu optimálneho 3D ukladania kovových súčiastok na oceľové plechy ($500 \times 500\text{ cm}$, max. $200\text{ kg}$) do pece na tepelné spracovanie. Algoritmus rešpektuje izolačné zóny ($5\text{ cm}$ od okraja, $10\text{ cm}$ medzi súčiastkami), rozdelenie do poldenných zmien (AM/PM) a hľadá optimálnu 3D orientáciu súčiastok s cieľom minimalizovať celkový počet použitých plechov.

---

## Požiadavky

* **Python:** 3.10 alebo novší (pre beh `main.py` sa používa čistý Python bez nutnosti inštalovať ďalšie knižnice).
* **Testovanie (voliteľné):** `pytest`

---

## Návod na spustenie

### 1. Spustenie hlavnej optimalizácie
Skript automaticky načíta oficiálny priemyselný dataset `data/a2v3.csv`, porovná 3D Optimalizátor s referenčným algoritmom Baseline a vygeneruje výstupné CSV súbory:

```bash
python main.py
```

### 2. Spustenie na vzorovom datasete
Cestu k vstupnému súboru je možné zadať ako parameter príkazového riadka:

```bash
python main.py data/sample_orders.csv
```

### 3. Spustenie automatizovaných testov

```bash
python -m pytest tests/ -v
```

---

## Výstupné súbory

Po dokončení behu skriptu sa v koreňovom adresári vytvoria:
* `output_optimized.csv` – optimalizované rozloženie súčiastok (5 stĺpcov podľa zadania: `tray_id,part_name,order_time,x,y`),
* `output_baseline.csv` – referenčné rozloženie súčiastok algoritmom Baseline.
