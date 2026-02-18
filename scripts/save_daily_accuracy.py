#!/usr/bin/env python3
"""Save daily accuracy to history file at end of day."""
import json
import os
import sys
from datetime import datetime

DATA_FILE = "/config/ems_accuracy_history.json"
FALLBACK_DATA_FILE = "/opt/homeassistant/config/ems_accuracy_history.json"

def get_data_file():
    if os.path.exists("/config"):
        return DATA_FILE
    return FALLBACK_DATA_FILE

def main():
    if len(sys.argv) < 3:
        print("Usage: save_daily_accuracy.py <forecast> <actual>")
        return
    
    forecast = float(sys.argv[1])
    actual = float(sys.argv[2])
    
    path = get_data_file()
    
    # Load existing history
    if os.path.exists(path):
        with open(path, 'r') as f:
            history = json.load(f)
    else:
        history = {"days": [], "current_day_forecast": None, "current_day_date": None}
    
    # Calculate accuracy
    if forecast > 0:
        error = abs(actual - forecast) / forecast * 100
        accuracy = max(0, min(100, 100 - error))
    else:
        accuracy = None
    
    # Add today's record
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    # Check if we already have today's record
    existing = [d for d in history["days"] if d.get("date") == today_str]
    if not existing:
        history["days"].append({
            "date": today_str,
            "forecast": round(forecast, 2),
            "actual": round(actual, 2),
            "accuracy": round(accuracy, 1) if accuracy is not None else None,
            "diff": round(actual - forecast, 2)
        })
    
    # Keep only last 30 days
    history["days"] = history["days"][-30:]
    
    # Reset for tomorrow
    history["current_day_forecast"] = None
    history["current_day_date"] = None
    
    with open(path, 'w') as f:
        json.dump(history, f, indent=2)
    
    print(f"Saved: forecast={forecast}, actual={actual}, accuracy={accuracy}")

if __name__ == "__main__":
    main()
