import os
import csv
import json
import time
from datetime import datetime
import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC_TELEMETRY = "factory/cell1/telemetry"

OS_DATA_DIR = "data"
OS_LOG_DIR = "logs"
CSV_PATH = os.path.join(OS_DATA_DIR, "telemetry_db.csv")
PROD_LOG_PATH = os.path.join(OS_LOG_DIR, "production_log.txt")
STATE_JSON_PATH = os.path.join(OS_DATA_DIR, "live_state.json")

os.makedirs(OS_DATA_DIR, exist_ok=True)
os.makedirs(OS_LOG_DIR, exist_ok=True)

CSV_HEADERS = [
    "Időpont",
    "Gépállapot",
    "Ciklusidő (s)",
    "Késleltetés (ms)",
    "Összes darab",
    "Selejt darab",
    "Állapot / Hiba",
    "Modell",
]

if not os.path.exists(CSV_PATH):
    with open(CSV_PATH, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(CSV_HEADERS)

# Műszak / futás összesített számlálói
metrics = {
    "prev_state": None,
    "state_transitions": 0,
    "total_samples": 0,
    "running_samples": 0,
    "downtime_samples": 0,
    "ts_seconds": 1.0,
}

def append_production_log(line: str):
    with open(PROD_LOG_PATH, mode="a", encoding="utf-8") as f:
        f.write(line + "\n")

def on_connect(client, userdata, flags, rc):
    print(f"[MONITOR] Csatlakozva az MQTT brókerhez (rc={rc})")
    client.subscribe(TOPIC_TELEMETRY, qos=1)

def on_message(client, userdata, msg):
    recv_epoch_ms = time.time() * 1000.0
    try:
        data = json.loads(msg.payload.decode("utf-8"))
    except Exception:
        return

    sent_epoch_ms = data.get("sent_epoch_ms", recv_epoch_ms)
    latency_ms = int(round(max(1.0, recv_epoch_ms - sent_epoch_ms), 0))

    curr_state = data.get("machine_state", "Üresjárat")
    timestamp = data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    short_time = timestamp.split(" ")[-1]
    model = data.get("model", "Standard Alkatrész")
    total_parts = int(data.get("total_parts", 0))
    scrap_parts = int(data.get("scrap_parts", 0))
    cycle_time_s = round(float(data.get("cycle_time_s", 0.0)), 3)
    sub_status = data.get("sub_status", "READY (Várakozik)")

    # 1. Állapotátmenetek számolása
    if metrics["prev_state"] is not None and curr_state != metrics["prev_state"]:
        metrics["state_transitions"] += 1
    metrics["prev_state"] = curr_state

    # 2. Működési idő és állásidő (percben) számolása (Ts = 1.0 s)
    metrics["total_samples"] += 1
    if curr_state == "Működik":
        metrics["running_samples"] += 1
    else:
        metrics["downtime_samples"] += 1

    total_downtime_min = round((metrics["downtime_samples"] * metrics["ts_seconds"]) / 60.0, 2)

    # 3. OEE komponensek számítása
    availability = (
        (metrics["running_samples"] / metrics["total_samples"]) * 100.0
        if metrics["total_samples"] > 0 else 0.0
    )
    performance = float(data.get("speed_pct", 100)) if curr_state == "Működik" else 0.0
    performance = min(100.0, performance)

    good_parts = max(0, total_parts - scrap_parts)
    quality = (good_parts / total_parts) * 100.0 if total_parts > 0 else 100.0

    oee = (availability / 100.0) * (performance / 100.0) * (quality / 100.0) * 100.0

    # 4. CSV naplózás (Legfrissebb 50 sor megtartása)
    formatted_cycle_time = str(cycle_time_s).replace('.', ',')
    new_row = [short_time, curr_state, formatted_cycle_time, latency_ms, total_parts, scrap_parts, sub_status, model]

    rows = []
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, mode="r", encoding="utf-8-sig") as f:
            reader = csv.reader(f, delimiter=";")
            for r in reader:
                rows.append(r)

    if not rows:
        rows.append(CSV_HEADERS)
        header = CSV_HEADERS
    else:
        header = rows[0]
        rows = rows[1:]

    rows.append(new_row)
    if len(rows) > 50:
        rows = rows[-50:]

    with open(CSV_PATH, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)

    # 5. Szerveroldali production log
    if data.get("error_code") == "E-402":
        append_production_log(f"[{timestamp}] WELDING FAULT DETECTED | Model: {model} | Error: E-402 (Túlterhelés)")
    elif data.get("part_completed"):
        qual_tag = "SCRAP" if data.get("is_scrap") else "OK"
        append_production_log(
            f"[{timestamp}] PART COMPLETED ({qual_tag}) | Model: {model} | Cycle: {cycle_time_s} s | Total: {total_parts}"
        )

    # 6. Élő állapot mentése a Streamlit dashboard számára
    live_snapshot = {
        **data,
        "latency_ms": latency_ms,
        "availability_pct": round(availability, 1),
        "performance_pct": round(performance, 1),
        "quality_pct": round(quality, 1),
        "oee_pct": round(oee, 1),
        "total_downtime_min": total_downtime_min,
        "state_transitions": metrics["state_transitions"],
    }
    with open(STATE_JSON_PATH, mode="w", encoding="utf-8") as f:
        json.dump(live_snapshot, f, ensure_ascii=False, indent=2)

def run_monitor():
    client = mqtt.Client(client_id="factory_cell_monitor")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_forever()

if __name__ == "__main__":
    run_monitor()