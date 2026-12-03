import time
import json
import random
import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC_TELEMETRY = "factory/cell1/telemetry"
TOPIC_CMD = "factory/cell1/control"

# Gyártási modellek definíciói
MODELS = {
    "Standard Alkatrész": {"nominal_cycle": 2.0, "scrap_rate": 0.05},
    "Komplex Elem": {"nominal_cycle": 3.5, "scrap_rate": 0.08},
    "Precíziós Tengely": {"nominal_cycle": 1.5, "scrap_rate": 0.02},
}

state = {
    "running": False,
    "machine_state": "Üresjárat",  # Üresjárat, Működik, Hiba, Blokkolt
    "sub_status": "READY (Várakozik)",
    "error_code": None,
    "fault_locked": False,         # Szigorú ipari biztonsági reteszelés hiba esetén
    "model": "Standard Alkatrész",
    "speed_pct": 100,
    "total_parts": 0,
    "scrap_parts": 0,
    "cycle_time_s": 2.0,
    "stations": {
        "S1": "Üresjárat",
        "M1": "Üresjárat",
        "Működik": "Üresjárat",
        "W1": "Üresjárat",
        "B1": "Üresjárat",
        "Q1": "Üresjárat",
    }
}

def on_connect(client, userdata, flags, rc):
    print(f"[SIMULATOR] Csatlakozva az MQTT brókerhez (rc={rc})")
    client.subscribe(TOPIC_CMD, qos=1)

def on_message(client, userdata, msg):
    global state
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        action = payload.get("action")
        
        print(f"[SIMULATOR] Parancs érkezett: {action}")

        if action == "START":
            # Ha reteszelve van hiba miatt, az Indítás szigorúan tiltott!
            if state["fault_locked"]:
                print("[SIMULATOR] FIGYELEM: Indítás elutasítva! A cella hiba miatt reteszelve van. Először RESET szükséges.")
                state["sub_status"] = "HIBA - Reteszelve (Reset szükséges)"
            else:
                state["running"] = True
                state["machine_state"] = "Működik"
                state["sub_status"] = "RUNNING (Termelés alatt)"
                state["error_code"] = None
                
        elif action == "STOP":
            if not state["fault_locked"]:
                state["running"] = False
                state["machine_state"] = "Üresjárat"
                state["sub_status"] = "READY (Várakozik)"
                
        elif action == "FAULT":
            # Szándékos hiba injektálás (E-402 Túlterhelés)
            state["running"] = False
            state["machine_state"] = "Hiba"
            state["sub_status"] = "FAULT (Heveny túlterhelés)"
            state["error_code"] = "E-402"
            state["fault_locked"] = True  # Szigorú reteszelés bekapcsolása
            
        elif action == "RESET":
            # Hibák nyugtázása és reteszelés feloldása
            state["fault_locked"] = False
            state["error_code"] = None
            state["machine_state"] = "Üresjárat"
            state["sub_status"] = "READY (Alaphelyzetbe állítva)"
            print("[SIMULATOR] Rendszer sikeresen nyugtázva (Reset).")
            
        elif action == "ESTOP":
            state["running"] = False
            state["machine_state"] = "Hiba"
            state["sub_status"] = "ESTOP (Vészleállító lenyomva)"
            state["error_code"] = "E-999"
            state["fault_locked"] = True
            
        elif action == "SET_MODEL":
            new_model = payload.get("model")
            if new_model in MODELS:
                state["model"] = new_model
                state["cycle_time_s"] = MODELS[new_model]["nominal_cycle"]
                print(f"[SIMULATOR] Modell váltva: {new_model}")
                
        elif action == "SET_SPEED":
            speed = payload.get("speed")
            if speed:
                state["speed_pct"] = int(speed)
                print(f"[SIMULATOR] Sebesség beállítva: {state['speed_pct']}%")

    except Exception as e:
        print(f"[SIMULATOR] Hiba a parancs feldolgozása közben: {e}")

def run_simulator():
    client = mqtt.Client(client_id="factory_cell_simulator")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    print("[SIMULATOR] Gyártócella szimulátor elindult...")

    while True:
        start_time = time.time()
        
        # ABSZOLÚT BIZTONSÁGI RETESZ: Ha hiba van, semmi más nem történhet!
        if state["fault_locked"]:
            state["running"] = False
            state["machine_state"] = "Hiba"
            state["sub_status"] = "HIBA - Reteszelve (Reset szükséges)"
            state["stations"] = {k: "RETEZELVE / HIBA" for k in state["stations"]}
            state["part_completed"] = False
            state["is_scrap"] = False
        
        # Ha a gép működik és NINCS hiba
        elif state["running"]:
            model_info = MODELS.get(state["model"], MODELS["Standard Alkatrész"])
            
            # Sebesség % figyelembe vétele a ciklusidőben
            effective_cycle = model_info["nominal_cycle"] * (100.0 / max(10, state["speed_pct"]))
            state["cycle_time_s"] = round(effective_cycle + random.uniform(-0.1, 0.1), 2)
            
            # Darabszám növelés
            state["total_parts"] += 1
            is_scrap = random.random() < model_info["scrap_rate"]
            if is_scrap:
                state["scrap_parts"] += 1
                
            state["part_completed"] = True
            state["is_scrap"] = is_scrap

            # Állomások frissítése normál üzemre
            state["stations"] = {
                "S1": "Adagolás Aktív",
                "M1": "Mozgatás",
                "W1": "Megmunkálás (OK)",
                "B1": "Pufferelt",
                "Q1": "Minőségellenőrzés OK",
            }

            # Időnkénti véletlenszerű ipari hiba szimuláció (pl. 3% esély a túlterhelésre futás közben)
            if random.random() < 0.01:
                state["running"] = False
                state["machine_state"] = "Hiba"
                state["sub_status"] = "FAULT - Hegesztési túlterhelés"
                state["error_code"] = "E-402"
                state["fault_locked"] = True
                print("[SIMULATOR] Belső hiba (E-402) keletkezett! A cella leállt és reteszelődött.")
        else:
            # Üresjárat / álló helyzet
            state["part_completed"] = False
            state["is_scrap"] = False
            state["stations"] = {k: "Üresjárat" for k in state["stations"]}

        # Telemetriai csomag összeállítása és küldése
        telemetry_payload = {
            "sent_epoch_ms": time.time() * 1000.0,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "machine_state": state["machine_state"],
            "sub_status": state["sub_status"],
            "error_code": state["error_code"],
            "model": state["model"],
            "speed_pct": state["speed_pct"],
            "total_parts": state["total_parts"],
            "scrap_parts": state["scrap_parts"],
            "cycle_time_s": state["cycle_time_s"],
            "part_completed": state.get("part_completed", False),
            "is_scrap": state.get("is_scrap", False),
            "stations": state["stations"],
        }

        client.publish(TOPIC_TELEMETRY, json.dumps(telemetry_payload), qos=1)

        # 1 másodperces ütemezés (1 Hz mintavételezés)
        time.sleep(1.0)

if __name__ == "__main__":
    run_simulator()