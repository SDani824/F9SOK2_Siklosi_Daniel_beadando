import json
import time
import os
import pandas as pd
import streamlit as st
import paho.mqtt.publish as publish

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC_CMD = "factory/cell1/control"

CSV_PATH = os.path.join("data", "telemetry_db.csv")
STATE_JSON_PATH = os.path.join("data", "live_state.json")
LOG_PATH = os.path.join("logs", "production_log.txt")

st.set_page_config(page_title="Gyártócella Felügyeleti Rendszer", layout="wide")

st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #161b22; border: 1px solid #30363d; padding: 15px; border-radius: 8px; }
    </style>
""", unsafe_allow_html=True)

col_h1, col_h2 = st.columns([5, 1])
with col_h1:
    st.title("🏭 Szimulált Gyártócella Valós Idejű Állapotfigyelő")
    st.caption("Ipar 4.0 intelligens telemetriai, modellvezérelt és OEE-elemző platform (MQTT pub/sub)")
with col_h2:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🛑 Vészleállítás", type="secondary", use_container_width=True, help="Kritikus biztonsági parancs (ESTOP): Azonnal leállítja a cellát, reteszelve az állapotgépet a hibaállapotba a balesetek és selejttermelés elkerülése érdekében."):
        publish.single(TOPIC_CMD, json.dumps({"action": "ESTOP"}), hostname=BROKER_HOST, port=BROKER_PORT)
        st.toast("Vészleállítási parancs elküldve a cellának!")

st.markdown("---")

tab_live, tab_stats, tab_log = st.tabs(["📊 Élő Gyártás", "📈 Statisztika és OEE Riport", "📄 Production Log"])

live_state = {}
if os.path.exists(STATE_JSON_PATH):
    try:
        with open(STATE_JSON_PATH, "r", encoding="utf-8") as f:
            live_state = json.load(f)
    except Exception:
        pass

if os.path.exists(CSV_PATH):
    try:
        df = pd.read_csv(CSV_PATH, sep=";")
    except Exception:
        df = pd.DataFrame()
else:
    df = pd.DataFrame()

# ----------------------------------------------------
# 1. FÜL: ÉLŐ GYÁRTÁS & CELLA
# ----------------------------------------------------
with tab_live:
    st.info(
        "💡 **Operátori vezérlőpult súgója:** Az **Indítás** gombbal indítható el az automatikus ciklus. "
        "Hiba (`E-402`) esetén a cella biztonsági okból leáll, és csak a **Reset** gombbal indítható újra."
    )
    
    c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4, c_ctrl5 = st.columns([1, 1, 1.2, 1, 1])
    with c_ctrl1:
        if st.button("▶️ Indítás", type="primary", use_container_width=True, help="Elindítja a ciklikus gyártási folyamatot az állapotgépben (ha nincs aktív hiba vagy vészleálljon)."):
            publish.single(TOPIC_CMD, json.dumps({"action": "START"}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast("Gyártási ciklus elindítva!")
    with c_ctrl2:
        if st.button("⏹️ Leállítás", use_container_width=True, help="Szabályos leállítási parancs: Visszaállítja a cellát Üresjárat (READY) állapotba, leállítva az aktív munkadarab-megmunkálást."):
            publish.single(TOPIC_CMD, json.dumps({"action": "STOP"}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast("Gyártás leállítva (Üresjárat).")
    with c_ctrl3:
        auto_refresh = st.toggle("⏱️ Élő frissítés (2s)", value=True, help="Be- vagy kikapcsolja a Streamlit felület automatikus, 2 másodpercenkénti ciklikus újratöltését a valós idejű monitorozáshoz.")
    with c_ctrl4:
        if st.button("⚠️ Hiba", use_container_width=True, help="Hibainjektálási tesztgomb: Szándékosan E-402 (túlterhelési) hibát generál a W1 megmunkáló állomáson a hibakezelés ellenőrzésére."):
            publish.single(TOPIC_CMD, json.dumps({"action": "FAULT"}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast("E-402 hiba injektálva!")
    with c_ctrl5:
        if st.button("✅ Reset", use_container_width=True, help="Nyugtázza a fennálló hibát (E-402), feloldja a reteszelést, és visszaállítja a rendszert Üresjáratba."):
            publish.single(TOPIC_CMD, json.dumps({"action": "RESET"}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast("Hiba nyugtázva, rendszer alaphelyzetben.")

    col_opt1, col_opt2 = st.columns(2)
    with col_opt1:
        selected_model = st.selectbox(
            "Termék / Modell kiválasztása",
            ["Standard Alkatrész", "Komplex Elem", "Precíziós Tengely"],
            help="Kiválasztható a gyártandó terméktípus. Minden modell eltérő névleges ciklusidővel és selejtaránnyal rendelkezik."
        )
        if st.button("Modellváltás alkalmazása", help="Elküldi a kiválasztott termékmodellt a szimulátornak MQTT-n keresztül."):
            publish.single(TOPIC_CMD, json.dumps({"action": "SET_MODEL", "model": selected_model}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast(f"Modell frissítve: {selected_model}")
    with col_opt2:
        speed = st.slider(
            "Szimulációs sebesség (%)", 50, 200, 100, 10,
            help="A szimuláció órajel-sebessége (50% = feleakkora tempó, 200% = duplájára gyorsított termelési ütem)."
        )
        if st.button("Sebesség mentése", help="Elküldi az új szimulációs sebességi tényezőt a brókernek."):
            publish.single(TOPIC_CMD, json.dumps({"action": "SET_SPEED", "speed": speed}), hostname=BROKER_HOST, port=BROKER_PORT)
            st.toast(f"Sebesség beállítva: {speed}%")

    st.markdown("---")

    if not live_state:
        st.info("ℹ️ **Várakozás adatokra:** Indítsd el a `monitor.py` és `simulator.py` folyamatokat!")
    else:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Aktuális Állapot", live_state.get("machine_state", "Üresjárat"), live_state.get("error_code"), help="A gyártócella pillanatnyi makroállapota az állapotgép szerint (pl. Működik, Üresjárat, Hiba, Blokkolt).")
        k2.metric("OEE Teljesítmény", f"{live_state.get('oee_pct', 0.0)} %", help="Teljes Eszközhatékonyság (Overall Equipment Effectiveness) = Rendelkezésre állás × Teljesítmény × Minőség.")
        k3.metric("Rendelkezésre állás", f"{live_state.get('availability_pct', 0.0)} %", help="A tényleges működési idő aránya a teljes megfigyelt üzemidőhöz képest.")
        k4.metric("Minőségi mutató", f"{live_state.get('quality_pct', 100.0)} %", help="A hibátlan (OK) darabok aránya a legyártott darabok összmennyiségéhez képest.")

        st.markdown("### Gyártócella Komponens Mátrix")
        st.caption(
            f"**Aktuális modell:** {live_state.get('model', 'Ismeretlen')} | "
            f"**Mért ciklusidő:** {live_state.get('cycle_time_s', 0.0)} s | "
            f"**Jelmagyarázat:** 🟢 Normál üzem / Üresjárat · 🟡 Torlódás / Várakozás · 🔴 Meghibásodás"
        )

        grid_cols = st.columns(5)
        stations = live_state.get("stations", {})
        station_items = [
            ("Adagoló (S1)", stations.get("S1", "Üresjárat")),
            ("Robotkar (M1)", stations.get("M1", "Üresjárat")),
            ("Megmunkáló (W1)", stations.get("W1", "Üresjárat")),
            ("Kimeneti Puffer (B1)", stations.get("B1", "Üresjárat")),
            ("Minőségellenőrzés (Q1)", stations.get("Q1", "Üresjárat")),
        ]
        for idx, (comp, st_val) in enumerate(station_items):
            with grid_cols[idx]:
                status_color = "🔴" if "Meghibásodás" in str(st_val) else ("🟡" if "Torlódás" in str(st_val) else "🟢")
                st.markdown(
                    f"<div style='background: #161b22; border: 1px solid #30363d; padding: 10px; border-radius: 6px; text-align: center;' "
                    f"title='CPS Komponens állapot: {st_val}'>"
                    f"<b>{comp}</b><br>{status_color} {st_val}</div>",
                    unsafe_allow_html=True
                )

# ----------------------------------------------------
# 2. FÜL: STATISZTIKA & OEE RIPORT
# ----------------------------------------------------
with tab_stats:
    st.subheader("⏱️ Állapotgép és állásidő mutatók (Műszak összesítő)")
    stat_c1, stat_c2, stat_c3 = st.columns(3)
    with stat_c1:
        st.metric(
            label="Teljes állásidő",
            value=f"{live_state.get('total_downtime_min', 0.0):.2f} perc",
            help="Az üresjárati, hibás (E-402) és puffer-torlódási (blokkolt) állapotokban eltöltött összesített idő percben."
        )
    with stat_c2:
        st.metric(
            label="Állapotátmenetek száma",
            value=f"{live_state.get('state_transitions', 0)} db",
            help="A gépállapotok közötti diszkrét váltások összesített száma a műszak futása alatt."
        )
    with stat_c3:
        st.metric(
            label="Rendelkezésre állás",
            value=f"{live_state.get('availability_pct', 0.0)} %",
            help="A működési időszelet százalékos aránya az összes mintavételi ponthoz képest."
        )

    st.markdown("---")
    st.subheader("📈 Ciklusidő és hálózati késleltetés tendenciák")
    st.caption("Az alábbi grafikon a szimulátor és a feldolgozó közötti valós idejű ciklusidő-ingadozást (jitter) és az MQTT üzenetátviteli késleltetést mutatja.")
    
    with st.expander("ℹ️ Hogyan számolja a rendszer az OEE mutatókat? (Kattints a kibontáshoz)"):
        st.markdown("""
        Az **OEE (Overall Equipment Effectiveness)** a gyártási hatékonyság kulcsmutatója:
        - **Rendelkezésre állás (Availability):** Működési idő / Teljes megfigyelt üzemidő.
        - **Teljesítmény (Performance):** Aktív termelési sebesség aránya a névleges ütemhez képest.
        - **Minőség (Quality):** Hibátlan darabok száma / Összes legyártott darab.
        - **OEE:** $\\text{Rendelkezésre állás} \\times \\text{Teljesítmény} \\times \\text{Minőség}$
        """)

    if not df.empty:
        df_chart = df.copy()
        if "Ciklusidő (s)" in df_chart.columns:
            df_chart["Ciklusidő (s)"] = (
                df_chart["Ciklusidő (s)"]
                .astype(str)
                .str.replace("'", "", regex=False)
                .str.replace(" s", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
            df_chart["Ciklusidő (s)"] = pd.to_numeric(df_chart["Ciklusidő (s)"], errors="coerce").fillna(0.0)

        chart_df = df_chart.tail(50).set_index("Időpont")[["Ciklusidő (s)", "Késleltetés (ms)"]]
        st.line_chart(chart_df, use_container_width=True)

        st.subheader("📋 Gyártócella mérési adatok (legutóbbi 15 rekord)")
        display_cols = ["Időpont", "Gépállapot", "Ciklusidő (s)", "Összes darab", "Selejt darab", "Állapot / Hiba"]
        st.dataframe(df[display_cols].tail(15).iloc[::-1], use_container_width=True, hide_index=True)

        st.caption("A legfrissebb 50 telemetriai rekord letölthető elemzéshez:")
        export_df = df.tail(50).copy()
        csv_data = export_df.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            "📥 Legfrissebb 50 sor exportálása (CSV)",
            data=csv_data,
            file_name="gyartocella_riport.csv",
            mime="text/csv",
            help="Letölti a mozgó ablakos CSV naplófájl legfrissebb 50 sorát pontosvesszős elválasztással."
        )
    else:
        st.info("Nincsenek elérhető statisztikai adatok. Indítsd el a szimulációt az első fülön!")

# ----------------------------------------------------
# 3. FÜL: PRODUCTION LOG
# ----------------------------------------------------
with tab_log:
    st.subheader("📄 Élő szerver oldali production log")
    st.caption(f"A háttérben futó `monitor.py` minden elkészült munkadarabot és hibát azonnal lemezre ír (`{LOG_PATH}`).")

    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            log_content = f.read()
        st.text_area("Napló tartalom (legfrissebb események alul)", log_content, height=350, help="Szerveroldali eseménynapló az elvégzett munkákról és hibákról.")
        
        col_log1, col_log2 = st.columns(2)
        with col_log1:
            with open(LOG_PATH, "rb") as f:
                st.download_button(
                    "📥 Teljes TXT napló letöltése",
                    f,
                    file_name="production_log.txt",
                    mime="text/plain",
                    use_container_width=True,
                    help="Letölti a teljes szöveges production logot."
                )
        with col_log2:
            if st.button("🗑️ Napló tartalmának törlése", type="secondary", use_container_width=True, help="Kiüríti a production_log.txt fájl tartalmát."):
                try:
                    open(LOG_PATH, "w", encoding="utf-8").close()
                    st.toast("Napló sikeresen kiürítve!")
                    time.sleep(0.5)
                    st.rerun()
                except Exception as e:
                    st.error(f"Hiba a törlés során: {e}")
    else:
        st.info("A naplófájl még nem létezik. Indítsd el a `monitor.py` folyamatot!")

# Méréstechnikai leírás
st.markdown("---")
st.subheader("⚙️ Méréstechnikai és hibakezelési leírás")
st.info("""
- **MQTT QoS 1 (At least once):** Biztosítja, hogy az állapotváltások és hibajelzések hálózati ingadozás esetén sem vesznek el a szimulátor és a monitor között.
- **Állapotgép védelem:** A `Hiba (E-402)` állapotból a cella nem térhet vissza automatikusan termelésbe; operátori nyugtázás (`Reset`) szükséges az `Üresjárat` állapotba lépéshez.
- **Mérési bizonytalanság:** ±15.0 ms operációs rendszeri ütemezési jitter mellett 1.0 Hz ($T_s = 1.0\\text{ s}$) névleges mintavételezéssel.
""")

if auto_refresh:
    time.sleep(2)
    st.rerun()