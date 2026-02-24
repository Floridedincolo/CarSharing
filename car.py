"""
Car Telematics Module
Simulates a car's telematics unit. Run one instance per car.
Usage: python car.py <VIN> <PORT>
"""
import socket
import threading
import sys
import json
from protocol import CAR_UNLOCK, CAR_LOCK, CAR_CHECK_STATE

class Car:
    def __init__(self, vin: str):
        self.vin = vin
        self.locked = True
        self.doors_closed = True
        self.lights_off = True

    def handle(self, msg: dict) -> dict:
        cmd = msg.get("cmd")
        if cmd == CAR_UNLOCK:
            self.locked = False
            print(f"[{self.vin}] Unlocked.")
            return {"ok": True}
        elif cmd == CAR_LOCK:
            self.locked = True
            print(f"[{self.vin}] Locked.")
            return {"ok": True}
        elif cmd == CAR_CHECK_STATE:
            state_ok = self.doors_closed and self.lights_off
            print(f"[{self.vin}] State check: doors_closed={self.doors_closed}, lights_off={self.lights_off}")
            return {"ok": state_ok, "doors_closed": self.doors_closed, "lights_off": self.lights_off}
        return {"ok": False, "error": "unknown command"}


def client_thread(conn, car: Car):
    with conn:
        data = conn.recv(4096)
        if data:
            msg = json.loads(data.decode())
            response = car.handle(msg)
            conn.sendall(json.dumps(response).encode())


def main():
    if len(sys.argv) != 3:
        print("Usage: python car.py <VIN> <PORT>")
        sys.exit(1)

    vin, port = sys.argv[1], int(sys.argv[2])
    car = Car(vin)

    # Expose a simple control interface so the demo can toggle state
    def control_loop():
        print(f"[{vin}] Controls: (d)oors toggle, (l)ights toggle, (s)tate, (q)uit")
        while True:
            cmd = input().strip().lower()
            if cmd == 'd':
                car.doors_closed = not car.doors_closed
                print(f"  doors_closed = {car.doors_closed}")
            elif cmd == 'l':
                car.lights_off = not car.lights_off
                print(f"  lights_off = {car.lights_off}")
            elif cmd == 's':
                print(f"  locked={car.locked}, doors_closed={car.doors_closed}, lights_off={car.lights_off}")
            elif cmd == 'q':
                break

    threading.Thread(target=control_loop, daemon=True).start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("localhost", port))
        srv.listen()
        print(f"[{vin}] Telematics listening on port {port}")
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=client_thread, args=(conn, car), daemon=True).start()


if __name__ == "__main__":
    main()
