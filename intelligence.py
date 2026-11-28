import numpy as np
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

FEATURES = ["pm25", "pm10", "no2", "temperature", "humidity", "wind_speed",
            "traffic_index", "construction_index", "industrial_index"]

class AirIntelligence:
    """Demo ML models trained on reproducible synthetic data; not regulatory models."""
    def __init__(self):
        rng = np.random.default_rng(42)
        n = 2600
        traffic = rng.uniform(5, 100, n)
        construction = rng.uniform(0, 100, n)
        industry = rng.uniform(0, 100, n)
        wind = rng.uniform(.4, 7, n)
        humidity = rng.uniform(25, 90, n)
        temp = rng.uniform(18, 40, n)
        pm25 = np.maximum(4, (17 + .27*traffic + .2*construction + .14*industry) /
                          (.72 + .13*wind) + rng.normal(0, 7, n))
        pm10 = pm25 * rng.uniform(1.5, 2.35, n)
        no2 = np.maximum(2, .39*traffic + .16*industry + rng.normal(0, 5, n))
        X = np.column_stack([pm25, pm10, no2, temp, humidity, wind, traffic, construction, industry])
        y = np.maximum(4, pm25 * (1.0 + rng.uniform(.02, .22, n)) +
                       .035*construction + .018*traffic - .8*wind + rng.normal(0, 3, n))
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=.2, random_state=42)
        self.model = RandomForestRegressor(n_estimators=120, max_depth=12, min_samples_leaf=2,
                                           random_state=42, n_jobs=-1)
        self.model.fit(X_train, y_train)
        self.mae = float(mean_absolute_error(y_test, self.model.predict(X_test)))
        self.anomaly = IsolationForest(contamination=.07, random_state=42)
        self.anomaly.fit(X_train)

    def forecast(self, reading):
        base = np.array([[float(reading.get(k, 0)) for k in FEATURES]])
        predictions = []
        for step, factor in enumerate([1.00, 1.04, 1.08, 1.02, .96, .92], start=1):
            x = base.copy()
            x[0, 0] *= factor
            x[0, 1] *= factor
            x[0, 6] = min(100, x[0, 6] * (1 + (factor - 1) * 2))
            predictions.append(round(max(0, float(self.model.predict(x)[0])), 1))
        risk = "Critical" if max(predictions) >= 90 else "High" if max(predictions) >= 60 else "Moderate" if max(predictions) >= 35 else "Low"
        return {"horizon_hours": [1,2,3,4,5,6], "pm25": predictions,
                "risk": risk, "model_mae": round(self.mae, 2),
                "model_label": "Random Forest • synthetic demo training data"}

    def is_anomaly(self, reading):
        x = np.array([[float(reading.get(k, 0)) for k in FEATURES]])
        return bool(self.anomaly.predict(x)[0] == -1)

def source_analysis(r):
    # Transparent heuristic indicator scores, not measured source apportionment.
    traffic = float(r["traffic_index"]) * .72 + float(r["no2"]) * .28
    construction = float(r["construction_index"]) * .82 + max(0, float(r["pm10"])-float(r["pm25"])) * .18
    industry = float(r["industrial_index"]) * .78 + float(r["co"]) * 22
    vals = {"Traffic-related indicator": traffic,
            "Construction-dust indicator": construction,
            "Industrial-activity indicator": industry}
    total = sum(vals.values()) or 1
    return [{"source": k, "score": round(v,1), "share": round(v/total*100,1)}
            for k,v in sorted(vals.items(), key=lambda x:x[1], reverse=True)]
