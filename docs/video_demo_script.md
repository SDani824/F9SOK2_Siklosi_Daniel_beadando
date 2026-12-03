# Bemutatóvideó forgatókönyv (3–4 perc)

**Javasolt fájlnév:** `docs/demo_video/gyartocella_demo.mp4`  
**Rögzítési eszköz:** Windows Xbox Game Bar (`Win + Alt + R`) vagy OBS Studio (1080p, 30 fps).

---

## 1. Bevezetés és architektúra áttekintése (0:00 – 0:45)
* **Képernyő:** VS Code projektstruktúra (`src/`, `data/`, `logs/`, `docker-compose.yml`, `Start_Gyartocella.ps1`).
* **Narráció:** A projekt célja egy szimulált gyártócella valós idejű állapotfigyelése és OEE-mutatóinak számítása MQTT-alapú publish/subscribe architektúrával. Bemutatom a fő komponenseket: az Eclipse Mosquitto brókert, a Python szimulátort, az adatfeldolgozó monitort és a Streamlit webes kezelőfelületet.

## 2. Rendszer indítása és alapállapot (0:45 – 1:15)
* **Művelet:** PowerShell terminálban a `docker compose up -d mosquitto`, majd a `.\Start_Gyartocella.ps1` futtatása. Megnyílik a böngészőben a `http://localhost:8501` felület.
* **Narráció:** A rendszer biztonsági okokból `Üresjárat` (`READY`) állapotban indul, mind az öt állomás (`S1` Adagoló, `M1` Robotkar, `W1` Megmunkáló, `B1` Puffer, `Q1` Minőségellenőrzés) várakozik.

## 3. Normál termelés, modellváltás és sebességszabályzás (1:15 – 2:10)
* **Művelet:** Az **Élő Gyártás** fülön az **Indítás** gomb megnyomása. Várakozás néhány ciklusig, majd modellváltás *Precíziós Tengely* típusra és a sebesség növelése $150\%$-ra.
* **Narráció:** Látható, ahogy a komponensmátrix zöldre vált, a ciklusidő a választott modellhez és sebességhez igazodik, az OEE mutatók pedig valós időben frissülnek.

## 4. Hibainjektálás, biztonsági reteszelés és nyugtázás (2:10 – 3:00)
* **Művelet:** A **⚠️ Hiba** gomb megnyomása (`E-402` túlterhelési hiba). Ezután a **▶️ Indítás** gomb megnyomása a retesz bizonyítására, végül a **✅ Reset** és **▶️ Indítás** gombok használata.
* **Narráció:** Hiba esetén a rendszer aktiválja a biztonsági reteszt (`RETEZELVE / HIBA`), és megakadályozza a közvetlen újraindítást. A termelés csak operátori `Reset` nyugtázás után folytatható.

## 5. Statisztika, OEE riportok és szerveroldali napló (3:00 – 3:45)
* **Művelet:** Átváltás a **Statisztika és OEE Riport** fülre (ciklusidő és hálózati késleltetés grafikon, CSV export bemutatása), majd a **Production Log** fül megnyitása (`PART COMPLETED` és `WELDING FAULT DETECTED` sorok ellenőrzése).
* **Narráció:** A monitor $1\text{ Hz}$-en mérte az MQTT késleltetést és a ciklusidőket, a naplóban pedig visszakövethető minden elkészült munkadarab és hibaesemény.