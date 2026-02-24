import json


MSG_REGISTER    = 0
MSG_QUERY_CARS  = 1
MSG_START_RENTAL = 2
MSG_END_RENTAL  = 3
MSG_SUCCESS     = 4
MSG_ERROR       = 5

# Car telematics internal messages
CAR_UNLOCK      = 10
CAR_LOCK        = 11
CAR_CHECK_STATE = 12


def encode(client_id: str, msg_id: int, payload: dict) -> bytes:
    data = json.dumps({"client_id": client_id, "msg_id": msg_id, "payload": payload})
    return data.encode()


def decode(raw: bytes) -> dict:
    return json.loads(raw.decode())


def send_msg(sock, client_id: str, msg_id: int, payload: dict):
    sock.sendall(encode(client_id, msg_id, payload))


def recv_msg(sock) -> dict:
    data = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
        try:
            return decode(data)
        except json.JSONDecodeError:
            continue