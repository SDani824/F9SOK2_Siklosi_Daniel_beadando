import json
import os

def generate_default_catalog():
    catalog = {
        "project": "Smart Manufacturing Cell",
        "models": [
            {"id": "std", "name": "Standard Alkatrész", "nominal_cycle_s": 2.0, "scrap_rate": 0.05},
            {"id": "complex", "name": "Komplex Elem", "nominal_cycle_s": 3.5, "scrap_rate": 0.08},
            {"id": "precision", "name": "Precíziós Tengely", "nominal_cycle_s": 1.5, "scrap_rate": 0.02}
        ]
    }
    os.makedirs("config", exist_ok=True)
    with open("config/welding_catalog.json", "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=4)
    print("[INFO] Gyártási katalógus sikeresen generálva: config/welding_catalog.json")

if __name__ == "__main__":
    generate_default_catalog()
