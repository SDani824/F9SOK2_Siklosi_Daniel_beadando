# Telemetriai méréstechnika, állapotgép-logika és biztonsági reteszelés audit

Ez a dokumentum a szimulált gyártócella valós idejű állapotfigyelő architektúrájának méréstechnikai megalapozottságát, a diszkrét állapotgép működését, a biztonsági reteszelési mechanizmusokat és az OEE-számítási modellt részletezi.

## 1. Méréstechnikai bizonytalanság és ütemezési jitter

A rendszerben a fizikai folyamatok mintavételezése idővezérelt módon történik a `src/simulator.py` és a `src/network_config.py` konfigurációja alapján:

* **Névleges mintavételezési frekvencia:** $f_s = 1,0\text{ Hz}$ ($T_s = 1,0\text{ s}$).
* **Operációs rendszeri ütemezési bizonytalanság (jitter):** $\pm 15,0\text{ ms}$. Mivel a szimulátor általános célú, nem valós idejű (non-RTOS) operációs rendszeren futó Python-folyamatként működik (`time.sleep(1.0)`), a szálütemezésből fakadóan az egyes telemetriai csomagok küldési időköze $\Delta t \in [985\text{ ms}, 1015\text{ ms}]$ tartományban ingadozhat.
* **Átviteli késleltetés (`latency_ms`) mérése:** minden telemetriai üzenet tartalmazza a küldés pillanatában rögzített ezredmásodperces időbélyeget (`sent_epoch_ms`). A fogadó oldali `monitor.py` a beérkezés pillanatában (`recv_epoch_ms`) kiszámítja az end-to-end késleltetést:

$$\text{latency\_ms} = \max\left(1, \text{round}\left(t_{\text{recv}} - t_{\text{sent}}\right)\right)$$

Lokális Docker környezetben futó Eclipse Mosquitto bróker esetén ez az érték jellemzően $1\text{ ms} - 5\text{ ms}$ között mozog, ami lehetővé teszi az állapotváltozások késedelem nélküli észlelését.

## 2. MQTT QoS 1 üzenetkezelés és adatintegritás

A szimulátor (`publisher`) és a monitor (`subscriber`) közötti kommunikáció az Eclipse Mosquitto 2.0 brókeren keresztül zajlik:

* **Telemetriai csatorna (`factory/cell1/telemetry`):** másodpercenkénti állapotjelentések küldése.
* **Vezérlő csatorna (`factory/cell1/control`):** operátori beavatkozások (`START`, `STOP`, `FAULT`, `RESET`, `ESTOP`, `SET_MODEL`, `SET_SPEED`) továbbítása.
* **QoS 1 (At least once) szemantika:** mindkét irányban legalább egyszeri kézbesítési garancia van érvényben (`PUBACK` visszaigazolással). Ez biztosítja, hogy hálózati ingadozás vagy átmeneti terhelés esetén se vesszen el egyetlen kritikus hibajelzés (`E-402`), vészleállítási parancs (`E-999`) vagy darabkészültségi esemény sem.

## 3. Diszkrét állapotgép és szigorú biztonsági reteszelés

A gyártócella működését négy egymástól tisztán elkülönített makroállapot (`src/state_machine.py` — `CellState`) írja le:

1. **`Üresjárat` (`IDLE`):** a cella üzemkész (`READY`), az állomások alaphelyzetben várakoznak.
2. **`Működik` (`RUNNING`):** aktív ciklikus gyártás folyik az öt munkaállomáson (`S1` Adagoló, `M1` Robotkar, `W1` Megmunkáló, `B1` Kimeneti Puffer, `Q1` Minőségellenőrzés).
3. **`Hiba` (`ERROR`):** kritikus meghibásodás (`E-402` hegesztési túlterhelés) vagy vészleállítás (`E-999` ESTOP) lépett fel.
4. **`Blokkolt` (`BLOCKED`):** puffer-torlódás miatti kényszerített várakozás.

### Biztonsági reteszelési szabály (`fault_locked`)

Ipari biztonságtechnikai elveknek megfelelően a rendszer **szigorú reteszelést** alkalmaz:

* Hiba (`FAULT` vagy `ESTOP`) bekövetkezésekor a `fault_locked` logikai jelző `True` értékre vált, a szimulátor azonnal leállítja a ciklust (`running = False`), és minden állomást `RETEZELVE / HIBA` státuszba zárol.
* Reteszelt állapotban a közvetlen **`START` parancs elutasításra kerül** (`HIBA - Reteszelve (Reset szükséges)`).
* A tiltás kizárólag tudatos operátori hibanyugtázással (**`RESET`**) oldható fel, amely visszaállítja a cellát `Üresjárat` állapotba, ahonnan már újra indítható a termelés.

## 4. OEE és műszakösszesítő mutatók levezetése

A `monitor.py` minden $1,0\text{ s}$-os mintavételi lépésben inkrementálisan számítja a műszak összesített hatékonysági mutatóit:

* **Teljes állásidő (`total_downtime_min`):** az összes nem termelő állapotban (`Üresjárat`, `Hiba`, `Blokkolt`) rögzített mintavételi pontok száma szorozva a mintavételi időközével ($T_s = 1,0\text{ s}$), percre átszámítva:

$$T_{\text{downtime}} = \frac{N_{\text{downtime}} \cdot T_s}{60} \quad [\text{perc}]$$

* **Állapotátmenetek száma (`state_transitions`):** minden olyan mintavételi ponton növekszik eggyel, ahol az aktuális makroállapot eltér az előző ciklusban mért állapottól ($S_t \neq S_{t-1}$).
* **Rendelkezésre állás ($\text{Availability}$):** a tényleges működési minták aránya az összes megfigyelt mintához képest:

$$\text{Availability} = \frac{N_{\text{running}}}{N_{\text{total}}} \cdot 100\%$$

* **Teljesítmény ($\text{Performance}$):** aktív termelés esetén a beállított sebességi tényező ($\min(100\%, \text{speed\_pct})$), állásidőben $0,0\%$.
* **Minőség ($\text{Quality}$):** a hibátlan darabok aránya a legyártott összmennyiséghez viszonyítva:

$$\text{Quality} = \frac{N_{\text{total\_parts}} - N_{\text{scrap\_parts}}}{N_{\text{total\_parts}}} \cdot 100\%$$

* **Teljes Eszközhatékonyság ($\text{OEE}$):**

$$\text{OEE} = \frac{\text{Availability}}{100} \cdot \frac{\text{Performance}}{100} \cdot \frac{\text{Quality}}{100} \cdot 100\%$$

## 5. Adatperzisztencia és tárolási rétegek

A feldolgozó réteg három egymást kiegészítő fájlformátumba menti az adatokat:

| Fájl elérési útja | Frissítési mód | Tartalom és szerep |
| :--- | :--- | :--- |
| `data/live_state.json` | Felülírás ($1,0\text{ Hz}$) | Pillanatnyi gépállapot, állomásmátrix és OEE mutatók a Streamlit HMI számára. |
| `data/telemetry_db.csv` | Mozgó ablak (max. 50 sor) | Idősoros mérési rekordok (`Időpont`, `Gépállapot`, `Ciklusidő`, `Késleltetés`, darabszámok) grafikonhoz és CSV exporthoz. |
| `logs/production_log.txt` | Hozzáfűzés (`append`) | Eseményvezérelt napló kizárólag az elkészült darabokról (`OK`/`SCRAP`) és a hibákról (`E-402`). |