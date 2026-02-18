#!/usr/bin/env python3
"""Get hourly load profile from Home Assistant database."""
import json
import sqlite3
from pathlib import Path
import os

# Try multiple paths
POSSIBLE_PATHS = [
    "/config/home-assistant_v2.db",  # Inside HA container
    "/opt/homeassistant/config/home-assistant_v2.db",  # External
    str(Path(__file__).parent.parent / "home-assistant_v2.db"),  # Relative
]

def find_db():
    for path in POSSIBLE_PATHS:
        if os.path.exists(path):
            return path
    return None

def get_load_profile():
    """Query average hourly load from last 14 days."""
    db_path = find_db()
    
    if not db_path:
        # Return fallback profile if no DB found
        fallback = {f"{h:02d}": 0.6 for h in range(24)}
        result = {
            "profile": fallback,
            "total_daily_kwh": 14.4,
            "sample_count": 0,
            "hours_with_data": 0,
            "error": "Database not found"
        }
        print(json.dumps(result))
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        query = """
        SELECT 
            CAST(strftime('%H', datetime(start_ts, 'unixepoch', 'localtime')) AS INTEGER) as hour,
            AVG(mean) / 1000.0 as avg_kwh
        FROM statistics 
        WHERE metadata_id = (
            SELECT id FROM statistics_meta 
            WHERE statistic_id = 'sensor.emma_moc_obciazenia'
        )
        AND start_ts > strftime('%s', 'now', '-14 days')
        GROUP BY hour
        ORDER BY hour
        """
        
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        
        # Build profile dict with zero-padded keys
        profile = {}
        for hour, avg_kwh in rows:
            key = f"{hour:02d}"
            profile[key] = round(avg_kwh, 3) if avg_kwh else 0.0
        
        # Fill missing hours with 0.6 fallback
        for h in range(24):
            key = f"{h:02d}"
            if key not in profile:
                profile[key] = 0.6
        
        # Calculate totals
        total = sum(profile.values())
        sample_count = len(rows)
        
        result = {
            "profile": profile,
            "total_daily_kwh": round(total, 2),
            "sample_count": sample_count,
            "hours_with_data": len(rows)
        }
        
        print(json.dumps(result))
        
    except Exception as e:
        # Return fallback profile on error
        fallback = {f"{h:02d}": 0.6 for h in range(24)}
        result = {
            "profile": fallback,
            "total_daily_kwh": 14.4,
            "sample_count": 0,
            "hours_with_data": 0,
            "error": str(e)
        }
        print(json.dumps(result))

if __name__ == "__main__":
    get_load_profile()
