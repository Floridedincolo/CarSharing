"""
Company Backend Server
Usage: python server.py
"""
import socket
import threading
import json
from protocol import (
    MSG_REGISTER, MSG_QUERY_CARS, MSG_START_RENTAL, MSG_END_RENTAL,
    MSG_SUCCESS, MSG_ERROR, CAR_UNLOCK, CAR_LOCK, CAR_CHECK_STATE,
    encode, decode
)

HOST, PORT = "localhost", 9000

# --- In-memory data stores ---
# clients: {client_id: {name, license_number, logged_in}}
clients: dict = {}

# cars: {vin: {location, port, available, rented_by}}
cars: dict = {
    "VIN001": {"location": "Downtown Parking A", "port": 9001, "available": True, "rented_by": None},
    "VIN002": {"location": "Airport Terminal 2",  "port": 9002, "available": True, "rented_by": None},
    "VIN003": {"location": "Central Station",     "port": 9003, "available": True, "rented_by": None},
}

lock = threading.Lock()


def car_command(port: int, cmd: int) -> dict:
    """Send a command to a car telematics module and return its response."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5)
            s.connect(("localhost", port))
            s.sendall(json.dumps({"cmd": cmd}).encode())
            return json.loads(s.recv(4096).decode())
    except Exception as e:
        return {"ok": False, "error": str(e)}


def handle_register(client_id: str, payload: dict) -> tuple[int, dict]:
    name = payload.get("name", "").strip()
    license_number = payload.get("license_number", "").strip()
    if not name or not license_number:
        return MSG_ERROR, {"message": "name and license_number are required"}
    with lock:
        clients[client_id] = {"name": name, "license_number": license_number, "logged_in": True}
    print(f"[SERVER] Registered client '{client_id}' ({name})")
    return MSG_SUCCESS, {"message": f"Welcome, {name}!"}


def handle_query_cars(client_id: str) -> tuple[int, dict]:
    if not clients.get(client_id, {}).get("logged_in"):
        return MSG_ERROR, {"message": "Not logged in"}
    with lock:
        available = [
            {"vin": vin, "location": info["location"]}
            for vin, info in cars.items() if info["available"]
        ]
    return MSG_SUCCESS, {"cars": available}


def handle_start_rental(client_id: str, payload: dict) -> tuple[int, dict]:
    if not clients.get(client_id, {}).get("logged_in"):
        return MSG_ERROR, {"message": "Not logged in"}
    vin = payload.get("vin")
    with lock:
        if vin not in cars:
            return MSG_ERROR, {"message": "Car not found"}
        car = cars[vin]
        if not car["available"]:
            return MSG_ERROR, {"message": "Car is not available"}
        car["available"] = False
        car["rented_by"] = client_id
        port = car["port"]

    result = car_command(port, CAR_UNLOCK)
    if not result.get("ok"):
        with lock:
            car["available"] = True
            car["rented_by"] = None
        return MSG_ERROR, {"message": "Car did not respond to unlock"}

    print(f"[SERVER] Rental started: client='{client_id}' car='{vin}'")
    return MSG_SUCCESS, {"message": f"Rental started. Car {vin} is unlocked."}


def handle_end_rental(client_id: str, payload: dict) -> tuple[int, dict]:
    if not clients.get(client_id, {}).get("logged_in"):
        return MSG_ERROR, {"message": "Not logged in"}
    vin = payload.get("vin")
    with lock:
        if vin not in cars:
            return MSG_ERROR, {"message": "Car not found"}
        car = cars[vin]
        if car["rented_by"] != client_id:
            return MSG_ERROR, {"message": "You are not renting this car"}
        port = car["port"]

    # Check car state before approving end rental
    state = car_command(port, CAR_CHECK_STATE)
    if not state.get("ok"):
        issues = []
        if not state.get("doors_closed", True):
            issues.append("close all doors")
        if not state.get("lights_off", True):
            issues.append("turn off exterior lights")
        msg = "Cannot end rental. Please: " + ", ".join(issues) if issues else "Car state check failed"
        return MSG_ERROR, {"message": msg}

    car_command(port, CAR_LOCK)
    with lock:
        car["available"] = True
        car["rented_by"] = None

    print(f"[SERVER] Rental ended: client='{client_id}' car='{vin}'")
    return MSG_SUCCESS, {"message": f"Rental ended. Car {vin} is locked and available."}


HANDLERS = {
    MSG_REGISTER:     lambda cid, p: handle_register(cid, p),
    MSG_QUERY_CARS:   lambda cid, p: handle_query_cars(cid),
    MSG_START_RENTAL: lambda cid, p: handle_start_rental(cid, p),
    MSG_END_RENTAL:   lambda cid, p: handle_end_rental(cid, p),
}


def client_thread(conn: socket.socket, addr):
    with conn:
        data = b""
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            data += chunk
            try:
                msg = decode(data)
            except json.JSONDecodeError:
                continue

            client_id = msg.get("client_id", "")
            msg_id = msg.get("msg_id")
            payload = msg.get("payload", {})

            handler = HANDLERS.get(msg_id)
            if handler:
                resp_id, resp_payload = handler(client_id, payload)
            else:
                resp_id, resp_payload = MSG_ERROR, {"message": "Unknown message"}

            conn.sendall(encode(client_id, resp_id, resp_payload))
            break


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, PORT))
        srv.listen()
        print(f"[SERVER] Company backend listening on {HOST}:{PORT}")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=client_thread, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()
