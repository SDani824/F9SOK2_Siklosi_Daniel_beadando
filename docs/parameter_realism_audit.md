# Paraméter-realizmus és méréstechnikai audit

Ez a dokumentum rögzíti a szimulált gyártócella folyamatparamétereinek, időzítési beállításainak és OEE-számítási modelljének méréstechnikai indoklását és szakmai korlátait.

## 1. Termékmodellek és ciklusidők

A `src/simulator.py` három diszkrét termékmodellt definiál, amelyek eltérő megmunkálási komplexitást és minőségi kockázatot szimulálnak:

| Termékmodell | Névleges ciklusidő ($T_{\text{nom}}$) | Véletlenszerű ingadozás (jitter) | Szimulált selejtarány | Ipari analógia |
| :--- | :---: | :---: | :---: | :--- |
| **Standard Alkatrész** | $2,0\text{ s}$ | $\pm 0,1\text{ s}$ | $5,0\%$ | Általános sorozatgyártott gépelem |
| **Komplex Elem** | $3,5\text{ s}$ | $\pm 0,1\text{ s}$ | $8,0\%$ | Többműveletes, nagyobb tűrésérzékenységű részegység |
| **Precíziós Tengely** | $1,5\text{ s}$ | $\pm 0,1\text{ s}$ | $2,0\%$ | Nagy pontosságú, automatizált finommegmunkálás |

* **Műszaki korlátozás:** a ciklusidők és selejtarányok oktatási demonstrációra kalibrált szintetikus értékek, amelyek lehetővé teszik a különböző termékek közötti teljesítmény- és minőségbeli eltérések gyors megfigyelését egy 3–5 perces mérési futás alatt.

## 2. Mintavételezési frekvencia és időzítési bizonytalanság

* **Mintavételezési gyakoriság:** $f_s = 1,0\text{ Hz}$ ($T_s = 1,0\text{ s}$).
* **Operációs rendszeri ütemezési bizonytalanság:** $\pm 15,0\text{ ms}$ (nem valós idejű Windows/Linux ütemező és a `time.sleep(1.0)` hívásból fakadó jitter).
* **Hálózati késleltetés (`latency_ms`):** a monitor minden beérkező üzenetnél kiszámítja a szimulátor küldési időbélyege (`sent_epoch_ms`) és a feldolgozás pillanata (`recv_epoch_ms`) közötti különbséget, amely lokális Docker bróker esetén jellemzően $1\text{ ms} - 5\text{ ms}$ között alakul.

## 3. Hibavalószínűség és biztonsági reteszelés

* **Véletlenszerű belső hiba:** aktív termelés (`Működik`) közben ciklusonként $p = 0,01$ ($1\%$) valószínűséggel következik be hegesztési túlterhelési hiba (`E-402`). Ez statisztikailag átlagosan 100 ciklusonként egyszer vált ki automatikus leállást.
* **Szigorú reteszelés (`fault_locked`):** a hibaállapotból (`E-402` vagy `E-999` vészleállítás) történő automatikus visszatérés tiltott. A rendszer megköveteli az operátori nyugtázást (`RESET`), amely biztosítja, hogy a hiba okának elhárítása nélkül a cella ne indulhasson újra.

## 4. OEE-mutatók számítási modellje

A `src/monitor.py` és `src/state_machine.py` az ipari szabványos Teljes Eszközhatékonyság (OEE) képletet alkalmazza:

$$\text{OEE} = \text{Availability} \times \text{Performance} \times \text{Quality}$$

* **Availability (Rendelkezésre állás):** a `Működik` állapotban töltött mintavételi lépések aránya az összes megfigyelt mintavételi ponthoz képest. Az `Üresjárat`, `Hiba` és `Blokkolt` állapotok állásidőnek minősülnek.
* **Performance (Teljesítmény):** aktív termelésnél a beállított sebességi tényező (`min(100%, speed_pct)`), állásidőben $0\%$.
* **Quality (Minőség):** a hibátlan (`OK`) munkadarabok aránya az összes legyártott darabszámhoz viszonyítva.