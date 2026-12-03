# Rendszerarchitektúra és ellenőrzési terv

## Cél és rendszerhatár

A rendszer egy ötlépcsős, diszkrét **intelligens gyártócella (Smart Manufacturing Cell)** működését szimulálja három eltérő termékmodellre (*Standard Alkatrész*, *Komplex Elem*, *Precíziós Tengely*). A rendszerhatár a szimulált állomások és virtuális szenzorok adatgenerálásától az MQTT-alapú publish/subscribe adatközvetítésen, állapotgép-ellenőrzésen és OEE-mutatószámításon át a Streamlit alapú operátori felügyeleti felületig és a fájlalapú adattárolásig terjed. Valódi ipari PLC, robotkar vagy fizikai megmunkálógép nem része a rendszernek.

## Adatforrások és tárolás

* **Szimulációs modellkonfiguráció (`src/simulator.py`):** a három termékmodell névleges ciklusidejét ($1,5\text{ s} - 3,5\text{ s}$) és selejtarányát ($2\% - 8\%$), valamint az öt munkaállomás (`S1`, `M1`, `W1`, `B1`, `Q1`) állapotát definiáló belső adatstruktúra.
* **MQTT telemetriai és vezérlő csatornák:** a `factory/cell1/telemetry` témán $1,0\text{ Hz}$-es mintavételezéssel ($T_s = 1,0\text{ s}$) JSON telemetriai csomagok haladnak, míg a `factory/cell1/control` témán operátori parancsok (`START`, `STOP`, `FAULT`, `RESET`, `ESTOP`, `SET_MODEL`, `SET_SPEED`) érkeznek **QoS 1** (legalább egyszeri kézbesítés) szinten.
* **Élő állapot-pillanatkép (`data/live_state.json`):** a monitor által minden mintavételi ciklusban frissített JSON fájl, amely a pillanatnyi gépállapotot, állomásmátrixot, hálózati késleltetést és OEE-mutatókat tartalmazza a megjelenítő réteg számára.
* **Mozgóablakos CSV napló (`data/telemetry_db.csv`):** pontosvesszős elválasztású (`;`), UTF-8-SIG kódolású idősoros adatállomány, amely mindig a **legfrissebb 50 telemetriai rekordot** tárolja grafikonrajzoláshoz és CSV exporthoz.
* **Szerveroldali eseménynapló (`logs/production_log.txt`):** közvetlen fájlba írással (`append`) rögzített szöveges napló, amely kizárólag az elkészült munkadarabok minősítését (`OK` / `SCRAP`) és a kritikus hibákat (`E-402`) tartalmazza.
* **Streamlit HMI (`src/dashboard.py`):** háromfüles webes operátori felület, amely 2 másodperces automatikus frissítéssel jeleníti meg az élő gyártási adatokat, a komponensmátrixot, az OEE statisztikákat és a szerveroldali naplót.

## CPS-komponensek és szerepek

* **Fizikai folyamat modellje:** az öt munkaállomásból álló gyártócella ciklikus anyagáramlása: Adagoló (`S1`), Robotkar (`M1`), Megmunkáló (`W1`), Kimeneti Puffer (`B1`) és Minőségellenőrzés (`Q1`).
* **Logikai komponensek:** állapotgép-vezérelt szimulátor/publisher (`simulator.py`), Eclipse Mosquitto 2.0 MQTT-bróker, telemetriai feldolgozó és OEE-számító monitor (`monitor.py`, `state_machine.py`), fájlalapú adattárak (`data/`, `logs/`) és Streamlit dashboard (`dashboard.py`).
* **Transzducer/szenzor szerepének szimulációja:** a szimulátor a kiválasztott termékmodell névleges paraméterei és a beállított sebesség ($50\% - 200\%$) alapján ciklusidőt, darabszámot, selejtállapotot és küldési időbélyeget (`sent_epoch_ms`) generál.
* **Emberi szerep:** az operátor a dashboardon kiválasztja a gyártandó termékmodellt, szabályozza a szimulációs sebességet, elindítja vagy leállítja a termelést, hiba esetén elvégzi a hibanyugtázást (`RESET`), vészhelyzetben aktiválja a vészleállítást (`ESTOP`), és CSV/TXT riportokat exportál.

![Használati eset diagram](uml/out/use_case/use_case.png)

## Architektúra és adatfolyam

![Telepítési architektúra diagram](uml/out/deployment/deployment.png)

### Konfigurációk és MQTT-üzenetek

A rendszer három modellkonfigurációt kezel (`Standard Alkatrész`, `Komplex Elem`, `Precíziós Tengely`), amelyek eltérő névleges ciklusidővel és selejtaránnyal rendelkeznek. A kommunikáció kétirányú MQTT-üzenetváltáson alapul:

* **`factory/cell1/telemetry` (Szimulátor $\rightarrow$ Monitor):** másodpercenként küldött JSON objektum, amely tartalmazza a küldési időbélyeget (`sent_epoch_ms`), a makroállapotot (`machine_state`), az alállapotot (`sub_status`), a hibakódot (`error_code`), az aktuális modellt, a sebességet, a darabszámokat (`total_parts`, `scrap_parts`), a mért ciklusidőt (`cycle_time_s`), a darabkészültségi jelzőket (`part_completed`, `is_scrap`) és az öt állomás pillanatnyi státuszát (`stations`).
* **`factory/cell1/control` (Dashboard $\rightarrow$ Szimulátor):** eseményvezérelt JSON parancsok (`{"action": "START"}`, `STOP`, `FAULT`, `RESET`, `ESTOP`, valamint `SET_MODEL` és `SET_SPEED` paraméterezett üzenetek).

### Ellenőrzés, állapotgép és hibakezelés

1. A gyártócella négy diszkrét makroállapotot kezel (`CellState` enumeráció): `Működik`, `Üresjárat`, `Hiba`, `Blokkolt`.
2. **Szigorú ipari biztonsági retesz (`fault_locked`):** kritikus hiba (`E-402` hegesztési túlterhelés, amely kézi hibainjektálással vagy futás közben ciklusonként $1\%$ valószínűséggel lép fel) vagy vészleállítás (`E-999` ESTOP) esetén a szimulátor reteszeli az állapotgépet.
3. Reteszelt állapotban minden munkaállomás `RETEZELVE / HIBA` státuszba vált, és a közvetlen `START` parancs elutasításra kerül (`HIBA - Reteszelve (Reset szükséges)`). A cella kizárólag operátori `RESET` nyugtázás után léphet vissza `Üresjárat` állapotba.
4. A monitor minden $1,0\text{ s}$-os mintavételi ponton kiszámítja az MQTT üzenetátviteli késleltetést ($\text{latency\_ms} = t_{\text{recv}} - t_{\text{sent}}$), követi az állapotátmenetek számát, és frissíti az OEE komponenseket ($\text{OEE} = \text{Availability} \times \text{Performance} \times \text{Quality}$).
5. A Streamlit felület élő frissítési ciklusideje $2,0\text{ s}$, amely automatikusan szinkronizálja a vezérlőpanelt, a komponensmátrixot, a grafikonokat és a naplónézetet.

![Működési folyamatábra](uml/out/activity/activity.png)

## Tesztterv

| Azonosító | Bemenet / Teszteset | Elvárt eredmény |
| :--- | :--- | :--- |
| **T01** | Rendszer indítása (`Start_Gyartocella.ps1`) | Mosquitto bróker elérhető, monitor, szimulátor és dashboard külön ablakban elindul, kezdőállapot: `Üresjárat`. |
| **T02** | `START` parancs küldése `Üresjárat` állapotból | Állapotváltás `Működik` státuszra, 5 állomás normál üzembe lép, darabszámláló növekszik. |
| **T03** | Modellváltás (`SET_MODEL`: *Precíziós Tengely*) | Névleges ciklusidő $1,5\text{ s} \pm 0,1\text{ s}$ tartományra módosul a következő cikluson. |
| **T04** | Sebesség módosítása (`SET_SPEED`: $200\%$) | Mért ciklusidő a névleges érték felére csökken, miközben a mintavételezés $1,0\text{ Hz}$ marad. |
| **T05** | Hibainjektálás (`FAULT` gomb) futás közben | Állapot azonnal `Hiba` (`E-402`), `fault_locked = True`, állomások `RETEZELVE / HIBA` státuszban, esemény naplózva a TXT-fájlban. |
| **T06** | `START` parancs küldése reteszelt hibaállapotban | Indítás elutasítva, a cella biztonsági okból `Hiba` állapotban marad. |
| **T07** | `RESET` parancs küldése hibaállapotban | Retesz feloldódik, hibakód törlődik, gépállapot `Üresjárat` státuszba tér vissza. |
| **T08** | Vészleállítás (`ESTOP` gomb) aktiválása | Azonnali leállás `Hiba` (`E-999`) kóddal, `fault_locked = True` aktiválása. |
| **T09** | Hálózati késleltetés (`latency_ms`) mérése | `sent_epoch_ms` és fogadási időbélyeg különbsége rögzítve a CSV-ben és a trendgrafikonon. |
| **T10** | Mozgóablakos CSV naplózás ellenőrzése | 50 rekord felett a `data/telemetry_db.csv` folyamatosan a legfrissebb 50 sort tartja meg. |
| **T11** | OEE mutatók számítása vegyes üzemmódban | Rendelkezésre állás, teljesítmény és minőség szorzata pontosan megjelenik a dashboardon. |
| **T12** | Riport exportálás (CSV és TXT) | Érvényes UTF-8-SIG kódolású `gyartocella_riport.csv` és `production_log.txt` fájl letöltése. |

## Korlátok és feltevések

A termékmodellek ciklusideje és selejtaránya demonstrációs célú szintetikus adat. A szoftveres szimuláció nem tartalmaz valós fizikai érzékelőket és hajtásokat; az operációs rendszeri folyamatütemezésből fakadó mérési bizonytalanság $\pm 15,0\text{ ms}$ jitter mellett értendő $1,0\text{ Hz}$-es ($T_s = 1,0\text{ s}$) mintavételezésnél. A sebesség $200\%$-ra növelése a szimulált megmunkálási idő skálázását jelenti, nem fizikai berendezésgyorsítást.

## Virtuális érzékelők és adatforrások

A rendszerben nincs fizikai szenzor. A mérési csatornákat a `src/simulator.py` állítja elő másodpercenkénti ($1,0\text{ Hz}$) időlépéses mintavételezéssel:

| Virtuális csatorna | Azonosító / Mező | Mértékegység | Mintavételezés | Leírás |
| :--- | :--- | :--- | :--- | :--- |
| Ciklusidő mérőmodul | `cycle_time_s` | $\text{s}$ | $1,0\text{ Hz}$ | Modellfüggő névleges ciklusidő sebességgel skálázva, $\pm 0,1\text{ s}$ ingadozással. |
| Darab- és minőségszenzor | `total_parts`, `scrap_parts` | $\text{db}$ | $1,0\text{ Hz}$ | Elkészült munkadarabok és a `Q1` állomáson kiszűrt selejtek számlálója. |
| Állomás- és hibaszenzor | `stations`, `error_code` | állapot / kód | $1,0\text{ Hz}$ | Az 5 munkaállomás (`S1`–`Q1`) állapota és a túlterhelési hibák (`E-402`) jelzése. |
| Időbélyeg / Jitter csatorna | `sent_epoch_ms` | $\text{ms}$ | $1,0\text{ Hz}$ | Ezredmásodperces küldési időbélyeg az MQTT átviteli késleltetés méréséhez. |

## Logikai beavatkozási és ember–gép interakciós pontok

| Azonosító | Beavatkozási pont | Kimenet | Fizikai hatás |
| :--- | :--- | :--- | :--- |
| **LA-INTERLOCK-01** | Biztonsági retesz (`fault_locked`) | Állapotgép zárolása `Hiba` (`E-402` / `E-999`) esetén | Nincs; szoftveres indítási tiltás a `RESET` parancsig. |
| **LA-MODEL-CFG-02** | Termékmodell-váltás (`SET_MODEL`) | Névleges ciklusidő és selejtarány átállítása | Nincs; a következő szimulált ciklus paramétereire hat. |
| **LA-SPEED-CTRL-03** | Sebességszabályzó (`SET_SPEED`) | Ciklusidő skálázása $50\% - 200\%$ tartományban | Nincs; a szimulációs ütemezésre hat. |

Az operátor a Streamlit dashboard gombjaival indítja és állítja le a gyártást (`START`, `STOP`), injektál hibát (`FAULT`), nyugtázza a reteszelést (`RESET`), aktiválja a vészleállítást (`ESTOP`), paraméterezi a cellát, és exportálja az eredményeket.

## 0. rendű adatfolyamdiagram (DFD Level 0)

```text
+-------------------+   MQTT Control (QoS 1)   +-----------------------+
|                   | -----------------------> |                       |
|     Operátor      |                          |  Gyártócella Szimulátor|
|  (Streamlit HMI)  | <----------------------- |    (simulator.py)     |
|                   |    JSON / CSV / TXT      |                       |
+-------------------+                          +-----------+-----------+
         ^                                                 |
         |                                      MQTT Telemetry (1 Hz)
         |                                                 |
+--------+----------+                          +-----------v-----------+
|  Fájl Adattárak   | <----------------------- |   Monitor & OEE       |
| (JSON, CSV, TXT)  |   Állapot & Napló írás   |    (monitor.py)       |
+-------------------+                          +-----------------------+
```

## Helyi hálózati kapcsolat és biztonság

Alapértelmezésben a szimulátor, a monitor és a dashboard a helyi `localhost:1883` címen futó Mosquitto brókerhez csatlakozik. LAN környezetben történő futtatáshoz a `src/network_config.py` fájlban, valamint a kliens modulok `BROKER` / `BROKER_HOST` konstansaiban kell megadni a bróker IP-címét (pl. `192.168.1.50`), és engedélyezni kell a `1883`-as TCP portot a tűzfalon.

**Biztonsági korlát:** a `data/mosquitto.conf` konfiguráció (`allow_anonymous true`, titkosítatlan TCP `1883`) kizárólag elkülönített oktatási laborhálózathoz készült. A portot internetre továbbítani tilos; üzemi környezetben TLS titkosítás, felhasználói hitelesítés és ACL jogosultságkezelés szükséges.

## UML-terv és bemutatóvideó

A rendszer tervezési nézeteit PlantUML forrásfájlok dokumentálják a `docs/uml/` mappában (`use_case.puml`, `deployment.puml`, `activity.puml`, `state_machine.puml`). A rendszer működését bemutató videó elkészítéséhez a `docs/video_demo_script.md` forgatókönyv nyújt iránymutatást.

![Gyártócella Állapotgép és Biztonsági Reteszelés](uml/out/state_machine/state_machine.png)