import os
import json
from flask import Flask, request, jsonify, render_template
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, scoped_session
from models import Base, Geofence, DeviceState, GeoEvent
from utils import is_inside_geofence
import redis
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")
REDIS_CHANNEL = os.getenv("REDIS_CHANNEL")
HOST = os.getenv("HOST")
PORT = int(os.getenv("PORT"))
DEBUG_STATE = os.getenv("DEBUG", "False").lower() == "true"

# Setup DB engine & session
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = scoped_session(sessionmaker(bind=engine))

# Create tables if not exist
Base.metadata.create_all(bind=engine)

# Redis client (publisher)
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

app = Flask(__name__)

@app.route("/")
def index():
    # jsonify({"service": "geo-fence-service", "status": "ok"})
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"service": "geo-fence-service", "status": "ok"})


def publish_exit_event(session, device_id: str, lat: float, lon: float, fence: Geofence | None):
    # Create a GeoEvent row and publish JSON message to Redis.

    event_payload = {
        "device_id": device_id,
        "event_type": "exit",
        "lat": lat,
        "lon": lon,
    }

    # Add row to DB
    geo_event = GeoEvent(
        device_id=device_id,
        event_type="exit",
        lat=lat,
        lon=lon,
        payload=event_payload
    )
    session.add(geo_event)

    # Publish to Redis
    try:
        redis_client.publish(REDIS_CHANNEL, json.dumps(event_payload))
    except Exception as e:
        app.logger.error(f"Failed to publish to Redis: {e}")

    return event_payload


@app.route("/location-check", methods=["POST"])
def location_check():
    payload = request.get_json(force=True)
    if not payload:
        return jsonify({"error": "invalid json"}), 400

    device_id = payload.get("device_id")
    lat = payload.get("lat")
    lon = payload.get("lon")

    if any(value is None for value in [device_id, lat, lon]):
        return jsonify({"error": "device_id, lat, lon required"}), 400

    # Check types and convert
    try:
        lat = float(lat)
        lon = float(lon)
    except ValueError:
        return jsonify({"error": "lat/lon must be numeric"}), 400

    session = SessionLocal()
    try:

        # Python loop method (POSTGIS ST_Contains alternative for larger datasets)
        geofences = session.query(Geofence).all()
        inside_any = False
        matching_fence = None
        for gf in geofences:
            if is_inside_geofence(lat, lon, gf):
                inside_any = True
                matching_fence = gf
                break
        new_state = "in" if inside_any else "out"

        # Load previous state
        device_state = session.query(DeviceState).get(device_id)
        prev_state = device_state.last_state if device_state else None

        publish_event = False
        event_payload = None

        # If state changed to 'out', publish exit event
        if prev_state is None:
            # first sighting: only publish if out
            if new_state == "out":
                publish_event = True
        else:
            if prev_state != new_state and new_state == "out":
                publish_event = True

        # Upsert device state
        if device_state:
            device_state.last_state = new_state
            device_state.last_lat = lat
            device_state.last_lon = lon
        else:
            device_state = DeviceState(
                device_id=device_id,
                last_state=new_state,
                last_lat=lat,
                last_lon=lon
            )
            session.add(device_state)


        # Publish event if needed
        if publish_event:
            event_payload = publish_exit_event(session, device_id, lat, lon, matching_fence)

        session.commit()

        return jsonify({
            "device_id": device_id,
            "state": new_state,
            "prev_state": prev_state,
            "published": publish_event,
            "event": event_payload
        }), 200

    except Exception as e:
        session.rollback()
        app.logger.exception("Error in location-check")
        return jsonify({"error": "internal_server_error", "detail": str(e)}), 500
    finally:
        SessionLocal.remove()


if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=DEBUG_STATE)
