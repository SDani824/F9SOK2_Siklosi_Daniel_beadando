from enum import Enum

class CellState(str, Enum):
    RUNNING = "Működik"
    IDLE = "Üresjárat"
    ERROR = "Hiba"
    BLOCKED = "Blokkolt"

VALID_TRANSITIONS = {
    CellState.IDLE: {CellState.RUNNING, CellState.ERROR},
    CellState.RUNNING: {CellState.IDLE, CellState.ERROR, CellState.BLOCKED},
    CellState.BLOCKED: {CellState.RUNNING, CellState.IDLE, CellState.ERROR},
    CellState.ERROR: {CellState.IDLE},  # Hibából csak nyugtázás (Üresjárat) után indulhat újra
}

def is_valid_transition(current_state: CellState, next_state: CellState) -> bool:
    if current_state == next_state:
        return True
    return next_state in VALID_TRANSITIONS.get(current_state, set())

def calculate_oee(durations: dict, total_parts: int, scrap_parts: int, ideal_cycle_time: float = 1.5) -> dict:
    total_time = sum(durations.values())
    if total_time <= 0:
        return {"availability": 0.0, "performance": 0.0, "quality": 0.0, "oee": 0.0, "downtime_min": 0.0}

    running_time = durations.get(CellState.RUNNING.value, 0.0)
    downtime_sec = durations.get(CellState.ERROR.value, 0.0) + durations.get(CellState.BLOCKED.value, 0.0)

    availability = running_time / total_time
    performance = min((total_parts * ideal_cycle_time) / running_time, 1.0) if running_time > 0 else 0.0
    quality = (total_parts - scrap_parts) / total_parts if total_parts > 0 else 1.0
    oee = availability * performance * quality

    return {
        "availability": round(availability * 100, 1),
        "performance": round(performance * 100, 1),
        "quality": round(quality * 100, 1),
        "oee": round(oee * 100, 1),
        "downtime_min": round(downtime_sec / 60.0, 2)
    }