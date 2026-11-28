from flask import Flask, jsonify, render_template, request
from datetime import datetime, timedelta
from aerono.database import init_db, rows, one, execute, now_iso
from aerono.demo_data import ZONES, make_reading
from aerono.intelligence import AirIntelligence, source_analysis

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False
init_db()
ai = AirIntelligence()

def latest_by_zone():
    result = []
    for zone, lat, lon in ZONES:
        r = one("SELECT * FROM readings WHERE zone=? ORDER BY id DESC LIMIT 1", (zone,))
        if r:
            r.update({"lat": lat, "lon": lon})
            result.append(r)
    return result

def risk_for(pm):
    return "Critical" if pm >= 90 else "High" if pm >= 60 else "Moderate" if pm >= 35 else "Low"

@app.route("/")
def home():
    return render_template("index.html")

@app.get("/api/overview")
def overview():
    latest = latest_by_zone()
    avg25 = round(sum(x["pm25"] for x in latest)/max(1,len(latest)),1)
    avg10 = round(sum(x["pm10"] for x in latest)/max(1,len(latest)),1)
    high = sum(1 for x in latest if x["pm25"] >= 60)
    open_incidents = one("SELECT COUNT(*) AS n FROM incidents WHERE status='Open'")["n"]
    planned = one("SELECT COUNT(*) AS n FROM interventions WHERE status='Planned'")["n"]
    return jsonify({"avg_pm25":avg25,"avg_pm10":avg10,"zones_monitored":len(latest),
                    "high_risk_zones":high,"open_incidents":open_incidents,
                    "planned_interventions":planned,"zones":latest,
                    "data_mode":"SIMULATED DEMO TELEMETRY"})

@app.get("/api/readings")
def readings():
    limit = min(200, max(1, int(request.args.get("limit",40))))
    return jsonify(rows("SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,))[::-1])

@app.post("/api/scan")
def scan():
    zone = request.json.get("zone") if request.is_json and request.json else None
    valid = [z[0] for z in ZONES]
    if zone not in valid:
        return jsonify({"error":"Select a valid monitoring zone."}), 400
    latest = one("SELECT COUNT(*) AS n FROM readings")["n"]
    r = make_reading(zone, hour_offset=latest, seed=100+latest)
    execute("""INSERT INTO readings(zone,pm25,pm10,no2,co,temperature,humidity,wind_speed,
               traffic_index,construction_index,industrial_index,created_at,is_demo)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,1)""",
            (r["zone"],r["pm25"],r["pm10"],r["no2"],r["co"],r["temperature"],r["humidity"],
             r["wind_speed"],r["traffic_index"],r["construction_index"],r["industrial_index"],now_iso()))
    if r["pm25"] >= 60:
        execute("""INSERT INTO incidents(zone,severity,title,detail,status,created_at)
                   VALUES(?,?,?,?,?,?)""",
                (zone,risk_for(r["pm25"]),"New particulate risk signal",
                 "New synthetic scan exceeded the demo high-risk threshold.",
                 "Open",now_iso()))
    return jsonify({"message":"Synthetic sensor scan recorded.","reading":r,"demo":True})

@app.get("/api/forecast")
def forecast():
    zone = request.args.get("zone", ZONES[0][0])
    r = one("SELECT * FROM readings WHERE zone=? ORDER BY id DESC LIMIT 1", (zone,))
    if not r: return jsonify({"error":"No readings for this zone"}),404
    return jsonify({"zone":zone, **ai.forecast(r)})

@app.get("/api/hotspots")
def hotspots():
    out=[]
    for r in latest_by_zone():
        out.append({"zone":r["zone"],"lat":r["lat"],"lon":r["lon"],
                    "pm25":r["pm25"],"pm10":r["pm10"],"risk":risk_for(r["pm25"]),
                    "source_indicators":source_analysis(r)})
    return jsonify(out)

@app.get("/api/source-analysis")
def source():
    zone=request.args.get("zone",ZONES[0][0])
    r=one("SELECT * FROM readings WHERE zone=? ORDER BY id DESC LIMIT 1",(zone,))
    if not r:return jsonify({"error":"Zone not found"}),404
    return jsonify({"zone":zone,"indicators":source_analysis(r),
                    "note":"Heuristic indicator shares from demo features; not measured emissions or validated source apportionment."})

@app.get("/api/interventions")
def interventions():
    return jsonify(rows("SELECT * FROM interventions ORDER BY id DESC LIMIT 50"))

@app.post("/api/interventions")
def create_intervention():
    data=request.get_json(silent=True) or {}
    zone=data.get("zone")
    action=data.get("action")
    allowed=["Targeted water misting recommendation","Cover exposed material loads",
             "Mechanical road sweeping","Wheel-wash inspection","Traffic flow review",
             "Construction activity rescheduling"]
    if zone not in [z[0] for z in ZONES] or action not in allowed:
        return jsonify({"error":"Invalid zone or intervention action."}),400
    r=one("SELECT pm25 FROM readings WHERE zone=? ORDER BY id DESC LIMIT 1",(zone,))
    reason=f"Recommended from latest demo PM2.5 reading ({r['pm25']} µg/m³) and activity indicators."
    ident=execute("""INSERT INTO interventions(zone,action,priority,reason,status,before_pm25,created_at)
                     VALUES(?,?,?,?,?,?,?)""",
                  (zone,action,risk_for(r["pm25"]),reason,"Planned",r["pm25"],now_iso()))
    return jsonify({"id":ident,"message":"Intervention added to the action queue."}),201

@app.patch("/api/interventions/<int:item_id>/complete")
def complete_intervention(item_id):
    item=one("SELECT * FROM interventions WHERE id=?",(item_id,))
    if not item:return jsonify({"error":"Intervention not found"}),404
    if item["status"]=="Completed":return jsonify({"error":"Already completed"}),400
    # Demonstration only: synthetic follow-up observation, not proof of physical impact.
    before=float(item["before_pm25"] or 0)
    after=round(max(5,before*0.88),1)
    execute("UPDATE interventions SET status='Completed',after_pm25=?,completed_at=? WHERE id=?",
            (after,now_iso(),item_id))
    return jsonify({"message":"Demo intervention closed with a simulated follow-up reading.",
                    "before_pm25":before,"after_pm25":after,
                    "change_percent":round((before-after)/before*100,1) if before else 0,
                    "demo":True})

@app.get("/api/incidents")
def incidents():
    return jsonify(rows("SELECT * FROM incidents ORDER BY id DESC LIMIT 40"))

@app.get("/api/health")
def health():
    return jsonify({"status":"ok","service":"AERONEXIS API","mode":"local demo"})

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000,debug=True)
