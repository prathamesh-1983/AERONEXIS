import math
import random
from datetime import datetime, timedelta, timezone

ZONES = [
    ("Airoli Industrial Belt", 19.159, 72.998),
    ("Thane Station Corridor", 19.186, 72.975),
    ("Ghansoli Construction Cluster", 19.126, 73.001),
    ("Vashi Highway Junction", 19.077, 72.998),
    ("Rabale MIDC Edge", 19.141, 73.001),
    ("Residential Green Zone", 19.205, 72.971),
]

def make_reading(zone, hour_offset=0, seed=7):
    rng = random.Random(seed + hour_offset + sum(ord(c) for c in zone))
    hour = (datetime.now() - timedelta(hours=hour_offset)).hour
    rush = 1.0 if hour in (8, 9, 10, 18, 19, 20) else 0.45
    traffic = max(8, min(100, 22 + rush * 60 + rng.uniform(-15, 15)))
    construction = max(0, min(100, rng.uniform(15, 85)))
    industrial = max(0, min(100, rng.uniform(10, 80)))
    wind = max(0.3, rng.uniform(1.0, 5.5))
    humidity = rng.uniform(35, 82)
    temp = rng.uniform(25, 36)
    base = 18 + traffic * .28 + construction * .19 + industrial * .12
    pm25 = max(5, base / (0.75 + wind * .12) + rng.uniform(-8, 10))
    pm10 = pm25 * rng.uniform(1.65, 2.25)
    no2 = max(3, traffic * .42 + industrial * .15 + rng.uniform(-5, 7))
    co = max(.1, traffic * .018 + rng.uniform(-.15, .25))
    return {
        "zone": zone, "pm25": round(pm25, 1), "pm10": round(pm10, 1),
        "no2": round(no2, 1), "co": round(co, 2),
        "temperature": round(temp, 1), "humidity": round(humidity, 1),
        "wind_speed": round(wind, 1), "traffic_index": round(traffic, 1),
        "construction_index": round(construction, 1),
        "industrial_index": round(industrial, 1)
    }

def seed_database(db):
    now = datetime.now(timezone.utc).astimezone()
    for z_idx, (zone, _, _) in enumerate(ZONES):
        for h in range(35, -1, -1):
            r = make_reading(zone, h, seed=30 + z_idx)
            ts = (now - timedelta(hours=h)).isoformat(timespec="seconds")
            db.execute("""INSERT INTO readings
                (zone,pm25,pm10,no2,co,temperature,humidity,wind_speed,traffic_index,
                 construction_index,industrial_index,created_at,is_demo)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1)""",
                (r["zone"],r["pm25"],r["pm10"],r["no2"],r["co"],r["temperature"],
                 r["humidity"],r["wind_speed"],r["traffic_index"],r["construction_index"],
                 r["industrial_index"],ts))
    for zone, _, _ in ZONES[:3]:
        db.execute("""INSERT INTO incidents(zone,severity,title,detail,status,created_at)
                      VALUES(?,?,?,?,?,?)""",
                   (zone, "High", "Elevated particulate signal",
                    "Synthetic demo event: PM10 and activity indicators are above the local baseline.",
                    "Open", now.isoformat(timespec="seconds")))
    db.commit()
