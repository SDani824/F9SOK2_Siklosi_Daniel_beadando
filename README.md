# GYÁRTÓCELLA — Valós idejű állapotfigyelő és OEE-elemző szimuláció

Ipar 4.0 oktatási demonstráció: ötlépcsős diszkrét gyártócella működésének szimulációja három termékmodellre, MQTT-alapú adatközvetítéssel, állapotgép- és biztonsági reteszelés-ellenőrzéssel, élő felügyelettel, OEE-mutatószámítással és automatizált egységteszt-csomaggal.

> **Fontos:** a termékmodellek és minden folyamatparaméter szintetikus, demonstrációs adat. Nem valós ipari gyártási specifikáció, és a szoftveres szimuláció nem helyettesíti a fizikai PLC-vezérlést vagy a hardveres biztonsági láncot.

## Gyors indítás Windows alatt

**Előfeltételek:** Python 3.10 vagy újabb, Docker Desktop WSL 2 támogatással, engedélyezett Virtual Machine Platform.

1. Indítsd el a Docker Desktopot, és várd meg, amíg a Docker Engine készen áll.
2. Indítsd el a konténerizált MQTT-brokert a projekt gyökérmappájából: `docker compose up -d mosquitto`
3. A projekt gyökérmappájában futtasd a **Start_Gyartocella.ps1** scriptet:
  - PowerShellből: `.\Start_Gyartocella.ps1`
  - Ha a Windows letiltja a script futtatását, csak az aktuális PowerShell-ablakra engedélyezheted: `Set-ExecutionPolicy -Scope Process Bypass`, majd futtasd újra a scriptet.
4. A script aktiválja a `.venv` virtuális környezetet, külön terminálablakokban megnyitja a monitort (`src/monitor.py`), a szimulátort (`src/simulator.py`) és a webes kezelőfelületet (`src/dashboard.py`).

A webes felület címe: **http://localhost:8501**

A monitor, a szimulátor és a dashboard három külön PowerShell-ablakban fut; hagyd nyitva ezeket a szimuláció közben. A gyártócella a kezelőfelület megnyitásakor **Üresjárat (`READY`) állapotban** van, és az **Élő Gyártás** fülön kézzel kell elindítani az **Indítás** gombbal. A kezelőfelületen kiválasztható a gyártandó **termékmodell**, és állítható a **szimuláció sebessége** 50% és 200% között, 10%-os lépésekkel; a folyamatparaméterek alapértékeit a `src/simulator.py` és a `src/network_config.py` rögzíti. 100%-os sebességnél a névleges ciklusidő modelltől függően **1,5 és 3,5 másodperc** között alakul (±0,1 s véletlenszerű folyamat-ingadozással). A ciklusidő szimulációs célérték, nem garantált fizikai gyártási teljesítmény.

## Projekt struktúra és automatizációk

A projekt a következő moduláris és professzionális mappaszerkezetet követi:

- **`.github/workflows/`**: GitHub Actions CI/CD automatizmusok:
  - `tests.yml`: Automatikusan lefuttatja a teszteket minden egyes `push` alkalommal.
  - `regenerate_catalog.yml`: Automatikusan újragenerálja a hegesztési katalógust módosítások esetén.
- **`config/`**: Rendszerkonfigurációs fájlok (pl. Mosquitto MQTT bróker és katalógus beállítások).
- **`data/`**: Helyi adatbázisok, JSON pillanatképek és mozgó ablakos CSV naplók (`telemetry_db.csv`, `live_state.json`).
- **`docs/`**: Részletes műszaki dokumentációk, DFD, architektúra, auditok és PlantUML diagramok.
- **`logs/`**: Szerveroldali eseménynaplók (`production_log.txt`).
- **`src/`**: A gyártócella szimuláció fő Python forráskódjai, üzleti logikája és állapotgépei.
- **`tests/`**: Egységtesztek gyűjteménye a rendszer megbízhatóságának ellenőrzésére.
- **`tools/`**: Segédszkriptek a szolgáltatások indításához, leállításához és a demó rögzítéséhez.

## Kézi indítás

A projekt gyökérmappájában, ha a virtuális környezet még nem létezik:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Indítsd el a Docker Desktopot, majd az MQTT-brokert:

```powershell
docker compose up -d mosquitto
```

Egy külön PowerShell-ablakban indítsd el a monitort:

```powershell
.\.venv\Scripts\Activate.ps1
python src/monitor.py
```

Egy második ablakban indítsd el a szimulátort:

```powershell
.\.venv\Scripts\Activate.ps1
python src/simulator.py
```

Egy harmadik ablakban indítsd a webes kezelőfelületet:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run src/dashboard.py
```

Ezután nyisd meg a **http://localhost:8501** címet. Az automatika nem indul el magától.

## Háromfüles felület

- **Élő Gyártás:** aktuális gépállapot és hibakód, valós idejű OEE mutatók, 5 állomásos komponens mátrix (`S1`, `M1`, `W1`, `B1`, `Q1`), indítás/leállítás, hibainjektálás, nyugtázás, modellválasztó és sebességszabályzó **50–200% között**.
- **Statisztika és OEE Riport:** műszak összesítő mutatók (teljes állásidő percben, állapotátmenetek száma, rendelkezésre állás), ciklusidő-ingadozás és hálózati késleltetés tendenciagrafikon, OEE-képlet magyarázat, legutóbbi 15 mérési rekord táblázata és a legfrissebb **50 sor exportálása CSV formátumban** (`gyartocella_riport.csv`).
- **Production Log:** egyetlen UTF-8 kódolású TXT-fájl (`logs/production_log.txt`), letöltéssel, **két másodpercenkénti élő frissítéssel** és naplóürítési gombbal. Üresjáratban nem generál felesleges sorokat; kizárólag elkészült munkadaraboknál és hibáknál készül bejegyzés.
- **Vészleállítás (`ESTOP`):** a dashboard jobb felső sarkában található gomb kritikus biztonsági leállítási parancsot küld (`E-999`). Azonnal leállítja a cellát, és **reteszeli az állapotgépet hibaállapotba**.
- **Automatizálás:** a 3 modell közül az operátor választja ki a gyártandó típust, a ciklus pedig az **Indítás** gomb megnyomásával indul. A mintavételezés minden esetben **1,0 Hz (`Ts = 1,0 s`)**.
- **Folyamatparaméterek:** a kézi hibainjektálás (**Hiba** gomb, `E-402`) mellett futás közben ciklusonként **1%-os valószínűséggel** véletlenszerű belső túlterhelési hiba (`E-402 - Túlterhelés`) is keletkezhet.
- **Hibakezelés és retesz:** bármilyen hiba (`E-402` vagy `E-999`) esetén a **szigorú ipari biztonsági retesz** (`fault_locked`) életbe lép, így a gép csak operátori **Reset** parancs után állítható vissza `Üresjárat` állapotba.
- **Statisztika:** a monitor futás közben folyamatosan összegzi a műszak mintavételi pontjait a pontos rendelkezésre állás és OEE kiszámításához, miközben a `data/telemetry_db.csv` fájlban **mozgó ablakkal a legfrissebb 50 rekordot** tartja meg.

## Termékmodellek és állomásmátrix

A szimulátor (`src/simulator.py`) három előre definiált termékmodell konfigurációját tartalmazza (`MODELS` szótár), eltérő névleges ciklusidővel és selejtaránnyal:

| Termék / Modell megnevezése | Névleges ciklusidő | Szimulált selejtarány |
|---|---:|---:|
| Standard Alkatrész | 2,0 s | 5% |
| Komplex Elem | 3,5 s | 8% |
| Precíziós Tengely | 1,5 s | 2% |

A gyártócella **öt logikai állomásból** áll, amelyek státusza a dashboard **Gyártócella Komponens Mátrix** paneljén követhető:

| Állomáskód | Komponens megnevezése | Normál üzemi állapot | Hiba / Reteszelt állapot |
|---|---|---|---|
| `S1` | Adagoló | `Adagolás Aktív` | `RETEZELVE / HIBA` |
| `M1` | Robotkar | `Mozgatás` | `RETEZELVE / HIBA` |
| `W1` | Megmunkáló | `Megmunkálás (OK)` | `RETEZELVE / HIBA` |
| `B1` | Kimeneti Puffer | `Pufferelt` | `RETEZELVE / HIBA` |
| `Q1` | Minőségellenőrzés | `Minőségellenőrzés OK` | `RETEZELVE / HIBA` |

A futási adatok a `data/` és `logs/` mappákban tárolódnak:
- **`data/live_state.json`:** a legfrissebb telemetriai csomag és a kiszámított OEE-mutatók JSON pillanatképe a Streamlit felület számára.
- **`data/telemetry_db.csv`:** pontosvesszős (`;`) elválasztású, UTF-8-SIG kódolású mozgó ablakos CSV napló (legfrissebb 50 rekord).
- **`logs/production_log.txt`:** szerveroldali eseménynapló.

## Production TXT log

A monitor minden eseményt egyetlen, UTF-8 kódolású fájlba ír: `logs/production_log.txt`. A napló dátumot és időt a helyi gép időzónája szerint rögzíti (`YYYY-MM-DD HH:MM:SS`). Minden esemény közvetlen fájlba írással (`append`) **azonnal lemezre kerül**; nem kell megvárni a program bezárását. A dashboard **Production Log** füle két másodpercenként újraolvassa a fájlt, így a napló gyártás közben is élőben követhető.

A napló az alábbi eseménytípusokat rögzíti:
- `PART COMPLETED (OK) | Model: <Modell> | Cycle: <Idő> s | Total: <Darab>`: a munkadarab minden állomáson hiba nélkül elkészült.
- `PART COMPLETED (SCRAP) | Model: <Modell> | Cycle: <Idő> s | Total: <Darab>`: a munkadarab elkészült, de a minőségellenőrzés (`Q1`) selejtnek minősítette.
- `WELDING FAULT DETECTED | Model: <Modell> | Error: E-402 (Túlterhelés)`: kritikus túlterhelési hiba történt a `W1` megmunkáló állomáson.

**Üresjáratban (`READY`) és reteszelt várakozás közben** a rendszer nem generál új naplósorokat, így a fájl tömören csak a darabszintű gyártási eredményeket és a hibákat tartalmazza.

## Állítható szimulációs sebesség

Az **Élő Gyártás** fülön a szimuláció sebessége **50% és 200% között** állítható 10%-os lépésekkel (alapértéke 100%). A módosított sebesség a **Sebesség mentése** gomb megnyomásakor MQTT-n (`SET_SPEED` parancs) keresztül **azonnal életbe lép a következő ciklustól**.

A tényleges ciklusidő számítása a névleges ciklusidő (`nominal_cycle`) és a beállított sebesség (`speed_pct`) arányából adódik (`nominal_cycle * (100.0 / max(10, speed_pct))`), amelyhez ciklusonként **±0,1 s véletlenszerű folyamat-ingadozás** adódik. A mintavételezés minden sebességfokozatban **1,0 Hz (`Ts = 1,0 s`)** marad, így a monitor pontosan tudja mérni a ciklusidő-változásokat és a **hálózati késleltetést (`latency_ms`)** a küldési (`sent_epoch_ms`) és fogadási (`recv_epoch_ms`) időbélyegek különbségéből.

## Állapotgép, biztonsági reteszelés és OEE-számítás

A gyártócella négy diszkrét makroállapotot kezel (`src/state_machine.py` — `CellState`):
- **`Működik` (`RUNNING`):** aktív ciklikus gyártás.
- **`Üresjárat` (`IDLE`):** üzemkész (`READY`), indításra várakozó állapot.
- **`Hiba` (`ERROR`):** meghibásodás (`E-402`) vagy vészleállítás (`E-999`).
- **`Blokkolt` (`BLOCKED`):** puffer-torlódás miatti várakozás.

Hiba (`FAULT` vagy `ESTOP`) bekövetkezésekor a szimulátor aktiválja a **`fault_locked = True`** reteszt. Ebben az állapotban minden állomás `RETEZELVE / HIBA` státuszba vált, a termelés leáll, és a közvetlen `START` parancs elutasításra kerül (`HIBA - Reteszelve (Reset szükséges)`). A rendszer **kizárólag operátori Reset parancs** elküldése után térhet vissza `Üresjárat` állapotba.

![Gyártócella Állapotgép és Biztonsági Reteszelés](docs/uml/out/state_machine/state_machine.png)

A monitor minden 1,0 másodperces mintavételi lépésben frissíti a műszak összesített mutatóit:
- **Rendelkezésre állás (Availability):** működési minták száma / összes minta × 100%.
- **Teljesítmény (Performance):** aktív termelésnél `min(100,0%, speed_pct)`, állásidőben 0,0%.
- **Minőség (Quality):** hibátlan darabok száma / összes legyártott darab × 100%.
- **OEE:** `Availability × Performance × Quality`.

**Műszaki korlátozás:** az operációs rendszeri ütemezési bizonytalanság **±15,0 ms jitter** mellett értendő 1,0 Hz-es mintavételezésnél. A sebesség 200%-ra emelése a szimulált ciklusidő skálázását jelenti, nem fizikai hajtásgyorsítást.

## Tesztek futtatása

A rendszer verifikációja egy **26 automatizált egységtesztből álló tesztcsomaggal** (11 modulban a `tests/` mappában), valamint kézi hibainjektálásos ellenőrzéssel végezhető el:

### Automatizált egységtesztek futtatása (`unittest`)

Aktivált virtuális környezetben (`.venv`) futtasd a teljes tesztkészletet:

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

A tesztmodulok az alábbi területeket fedik le:
- **`test_state_machine.py` & `test_fault_injection.py`:** állapotátmenetek, `fault_locked` biztonsági reteszelés, működés közbeni vészleállítás (`ESTOP`) és hibás JSON parancsok kezelése.
- **`test_simulator.py`, `test_product_models.py` & `test_speed_control.py`:** parancsfeldolgozás (`START`, `STOP`, `FAULT`, `RESET`), modellváltás ciklusideje és sebességszabályzás skálázása.
- **`test_monitor.py`, `test_production_logging.py` & `test_station_matrix.py`:** telemetriai feldolgozás, 50 soros mozgóablakos CSV-írás, eseménynaplózás és az 5 állomás (`S1`–`Q1`) státuszmátrixa.
- **`test_scrap_and_quality.py`, `test_dashboard_logic.py`, `test_jitter_and_timing.py` & `test_network_config.py`:** OEE- és minőségi határértékek, JSON-séma validáció, mintavételi jitter és hálózati paraméterek.

### Manuális verifikációs lépések

1. **Normál üzem tesztelése:** indítsd el a rendszert, válassz modellt, nyomd meg az **Indítás** gombot, és ellenőrizd az 1,0 Hz-es telemetriát, a CSV rekordok bővülését és a `PART COMPLETED` naplóbejegyzéseket.
2. **Hibainjektálás és biztonsági retesz ellenőrzése:** futás közben nyomd meg a **Hiba** gombot (`E-402`), majd próbáld meg közvetlenül az **Indítás** gombbal újraindítani a cellát. Igazold, hogy a szimulátor elutasítja az indítást mindaddig, amíg a **Reset** gombbal nem nyugtázod a hibát.
3. **Vészleállítás (`ESTOP`) teszt:** nyomd meg a **Vészleállítás** gombot, és ellenőrizd az `E-999` hibakód megjelenését, valamint az OEE rendelkezésre állási mutató csökkenését.

## Kilépés és teljes leállítás

A rendszer biztonságos leállításának menete:
1. A webes kezelőfelületen nyomd meg a **Leállítás** gombot, amely szabályosan `Üresjárat` (`READY`) állapotba állítja a gyártócellát.
2. Zárd be a futó PowerShell terminálablakokat (`monitor.py`, `simulator.py`, `streamlit`), vagy állítsd le őket a `Ctrl + C` billentyűkombinációval.
3. Állítsd le a projekt Mosquitto Docker konténerét a gyökérmappából:

```powershell
docker compose down
```

A **Docker Desktop maga továbbra is futva maradhat**, míg a projekt konténere és hálózati erőforrásai biztonságosan leállnak.

## Ismételt, duplikációmentes indítás

A **Start_Gyartocella.ps1** indítószkript tiszta munkamenetet biztosít:
- a `Start-Process` parancsok külön izolált PowerShell-ablakokban indítják el a `monitor.py`, a `simulator.py` és a `streamlit run src/dashboard.py` folyamatokat, mindegyikben aktiválva a helyi `.venv` virtuális környezetet;
- a `Start-Sleep -Seconds 1` várakozások biztosítják, hogy a feliratkozó (`monitor.py`) már aktívan figyelje az MQTT-brókert, mielőtt a szimulátor elkezdi küldeni az első telemetriai csomagokat;
- ha a `localhost:8501` port már foglalt egy korábbi Streamlit-példány miatt, a Streamlit automatikusan a következő szabad porton (`8502`) indul el, vagy a régi ablak bezárásával újra a `8501`-es portot használja.

## Hálózati beállítás – helyi gép vagy LAN

Alapértelmezésben a szimulátor, a monitor és a dashboard a helyi **`localhost:1883`** címen futó Mosquitto brókerhez csatlakozik (**QoS 1**). A hálózati és mintavételezési paraméterek a `src/network_config.py` fájlban, illetve a kliens modulok fejrészében találhatók:
- **Bróker cím és port:** `localhost:1883`
- **Telemetriai topic:** `factory/cell1/telemetry`
- **Vezérlő topic:** `factory/cell1/control`
- **Mintavételezési intervallum:** `1.0 s` (1,0 Hz)

Amennyiben a Mosquitto bróker a helyi hálózaton (LAN) egy másik gépen fut (pl. `192.168.1.50`), a `BROKER` / `BROKER_HOST` változók átírásával a szimulátor, a monitor és a dashboard külön számítógépeken is futtatható.

**Biztonság:** a mellékelt `data/mosquitto.conf` (`listener 1883`, `allow_anonymous true`, `persistence false`) anonim és titkosítatlan, ezért ez csak elkülönített oktatási hálózatban használható. A 1883-as portot ne tedd elérhetővé az internet felől. Üzemi használathoz hitelesítés, ACL, TLS és tűzfalszabályok szükségesek.

## Virtuális érzékelők és beavatkozási pontok

A szimulátor **három virtuális mérőcsatornát** szolgáltat minden 1,0 Hz-es telemetriai csomagban:
1. **Ciklusidő érzékelő (`cycle_time_s`):** másodpercben méri a megmunkálási ciklusidőt.
2. **Darabszám- és minőségérzékelő (`total_parts`, `scrap_parts`, `is_scrap`):** számlálja az elkészült munkadarabokat és a selejteket.
3. **Állomás- és hibaszenzorok (`stations`, `error_code`):** figyeli az öt munkaállomás (`S1`, `M1`, `W1`, `B1`, `Q1`) állapotát és a túlterhelési hibákat (`E-402`).

Nincs valós érzékelő a rendszerhez csatlakoztatva. A **logikai beavatkozási pontok** a biztonsági reteszelés aktiválása (`fault_locked`), a sebesség- és modellváltás, valamint a vészleállítás (`ESTOP`). Ezek szoftveres döntések, nem fizikai aktuátorok. Az operátori interakciók a dashboard gombjain keresztül valósulnak meg: `START`, `STOP`, `FAULT`, `RESET`, `ESTOP`, `SET_MODEL`, `SET_SPEED`.

## Dokumentáció és UML-tervek

A rendszer részletes műszaki leírásai és auditjai a `docs/` mappában találhatók:
- **`docs/architecture.md`:** rendszerarchitektúra, CPS-komponensek, MQTT-üzenetek, tesztterv (`T01`–`T12`) és DFD Level 0 adatfolyam.
- **`docs/state_and_oee_audit.md`:** diszkrét állapotgép, biztonsági reteszelés, méréstechnikai jitter és OEE-számítási modell.
- **`docs/parameter_realism_audit.md`:** a termékmodellek ciklusidejének és selejtarányának műszaki indoklása.
- **`docs/video_demo_script.md`:** részletes forgatókönyv és narrációs útmutató a rendszer bemutatóvideójához.

A rendszer tervezési nézeteit PlantUML források (`docs/uml/*.puml`) és exportált diagramok (`docs/uml/out/`) dokumentálják:

```text
+--------------------+   MQTT (QoS 1)    +--------------------+
|   simulator.py     | ----------------> |  Mosquitto Broker  |
| (Gyártócella iker) | <---------------- |   (Docker :1883)   |
+--------------------+   control topic   +---------+----------+
                                                   |
                                            telemetry topic
                                                   |
                                                   v
+--------------------+   JSON / CSV      +--------------------+
|    dashboard.py    | <---------------- |     monitor.py     |
|  (Streamlit HMI)   |                   | (OEE & Naplózás)   |
+--------------------+                   +--------------------+
```

### Telepítési architektúra (Deployment)
![Telepítési architektúra diagram](docs/uml/out/deployment/deployment.png)

### Használati esetek (Use Case)
![Használati eset diagram](docs/uml/out/use_case/use_case.png)

### Működési folyamatábra (Activity)
![Működési folyamatábra](docs/uml/out/activity/activity.png)

## Bemutatóvideó elkészítése

A beadandó követelményeihez tartozó működési demó rögzítéséhez (telepített FFmpeg környezetben) használd az alábbi parancsot:

```powershell
.\tools\Record-Gyartocella-Demo.ps1 -DurationSeconds 240
```

Mivel a szkript a teljes képernyőt rögzíti, indítás előtt érdemes bezárni minden személyes vagy nem odaillő ablakot. Az elkészült felvétel ajánlott mentési útvonala a `docs/demo_video/gyartocella_demo.mp4`, a bemutató menetét pedig a `docs/video_demo_script.md` foglalja össze. A videó rögzítését és a kész MP4 fájl repositoryba történő feltöltését manuálisan kell elvégezni.

A rendszer működését szemléltető videó "Gyártócella Felügyeleti Rendszer - Google Chrome 2026-12-03 20-16-06.mp4" néven elérhető a projekt ZIP fájljában.