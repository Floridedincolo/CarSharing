"""
Phone Application (Client)
Usage: python client.py <CLIENT_ID>
"""
import socket
import sys
import uuid
from protocol import (
    MSG_REGISTER, MSG_QUERY_CARS, MSG_START_RENTAL, MSG_END_RENTAL,
    MSG_SUCCESS, send_msg, recv_msg
)

SERVER = ("localhost", 9000)


def send_request(client_id: str, msg_id: int, payload: dict) -> dict:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect(SERVER)
        send_msg(s, client_id, msg_id, payload)
        return recv_msg(s)


def login(client_id: str) -> bool:
    print("\n--- Login ---")
    name = input("Full name: ").strip()
    license_number = input("Driver's license number: ").strip()
    resp = send_request(client_id, MSG_REGISTER, {"name": name, "license_number": license_number})
    print(f"Server: {resp['payload']['message']}")
    return resp["msg_id"] == MSG_SUCCESS


def query_cars(client_id: str) -> list:
    resp = send_request(client_id, MSG_QUERY_CARS, {})
    if resp["msg_id"] != MSG_SUCCESS:
        print(f"Error: {resp['payload']['message']}")
        return []
    cars = resp["payload"]["cars"]
    print("\nAvailable cars:")
    for i, car in enumerate(cars, 1):
        print(f"  {i}. VIN: {car['vin']}  Location: {car['location']}")
    return cars


def start_rental(client_id: str, vin: str) -> bool:
    resp = send_request(client_id, MSG_START_RENTAL, {"vin": vin})
    print(f"Server: {resp['payload']['message']}")
    return resp["msg_id"] == MSG_SUCCESS


def end_rental(client_id: str, vin: str) -> bool:
    resp = send_request(client_id, MSG_END_RENTAL, {"vin": vin})
    print(f"Server: {resp['payload']['message']}")
    return resp["msg_id"] == MSG_SUCCESS


def main():
    client_id = sys.argv[1] if len(sys.argv) > 1 else str(uuid.uuid4())[:8]
    print(f"=== CarSharing App | Client ID: {client_id} ===")

    # Step 1: Login
    if not login(client_id):
        print("Login failed. Exiting.")
        sys.exit(1)

    rented_vin = None

    while True:
        print("\nMenu:")
        if rented_vin:
            print("  [3] End rental")
        else:
            print("  [1] Query available cars")
            print("  [2] Start rental")
        print("  [q] Quit")

        choice = input("> ").strip().lower()

        if choice == "1" and not rented_vin:
            query_cars(client_id)

        elif choice == "2" and not rented_vin:
            cars = query_cars(client_id)
            if not cars:
                continue
            try:
                idx = int(input("Select car number: ")) - 1
                vin = cars[idx]["vin"]
            except (ValueError, IndexError):
                print("Invalid selection.")
                continue
            if start_rental(client_id, vin):
                rented_vin = vin

        elif choice == "3" and rented_vin:
            if end_rental(client_id, rented_vin):
                rented_vin = None

        elif choice == "q":
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()
