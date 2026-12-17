"""python detect.py VIDEO LAT LON USERNAME --weights pothole.pt   (needs: pip install ultralytics)"""
import argparse

import features
from server import App
from services.api.app.incidents import Incident


def record(app, confidence, lat, lon, user, video):
    if confidence < 0.5:
        return None
    incident = Incident("pothole", lat, lon, f"Camera detection, confidence {confidence:.2f}")
    incident.add_report(user)  # stays unverified until a moderator reviews it
    app.save(incident)
    return incident.id, features.add_evidence(app, user, video)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("lat", type=float); p.add_argument("lon", type=float); p.add_argument("user")
    p.add_argument("--weights", required=True, help="a model trained on potholes")
    a = p.parse_args()
    from ultralytics import YOLO
    best = 0.0
    for result in YOLO(a.weights)(a.video, stream=True, vid_stride=10, verbose=False):
        best = max([best, *(float(b.conf) for b in result.boxes if "pothole" in result.names[int(b.cls)].lower())])
    print(record(App(), best, a.lat, a.lon, a.user, a.video) or "no pothole found")
