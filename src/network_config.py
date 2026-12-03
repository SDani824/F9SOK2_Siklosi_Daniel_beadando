BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC_TELEMETRY = "factory/cell_01/telemetry"
TOPIC_CMD = "factory/cell_01/command"

SAMPLING_INTERVAL_SEC = 1.0  # Mintavételi gyakoriság: 1 Hz
TIMING_UNCERTAINTY_MS = 15.0 # Hálózati/ütemezési bizonytalanság (±15 ms)
DB_PATH = "data/cell_data.db"
LOG_PATH = "logs/production_log.txt"