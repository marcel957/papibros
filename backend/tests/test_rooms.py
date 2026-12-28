import pytest
from starlette.websockets import WebSocketDisconnect

from app.api.routes.rooms import CODE_ALPHABET


def test_create_room_requires_auth(client):
    assert client.post("/rooms").status_code == 401


def test_create_and_get_room(client, register_user):
    host = register_user("host")
    created = client.post("/rooms", headers=host["headers"])
    assert created.status_code == 200
    code = created.json()["code"]
    assert len(code) == 6
    assert all(char in CODE_ALPHABET for char in code)

    info = client.get(f"/rooms/{code.lower()}")
    assert info.status_code == 200
    assert info.json() == {
        "code": code,
        "stage": 1,
        "status": "waiting",
        "count": 0,
        "host": "host",
    }
    assert client.get("/rooms/TIDAKA").status_code == 404


def test_websocket_rejects_invalid_token(client, register_user):
    host = register_user("host")
    code = client.post("/rooms", headers=host["headers"]).json()["code"]

    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect(f"/ws/rooms/{code}?token=invalid"):
            pass
    assert exc.value.code == 1008


def test_websocket_connects_and_broadcasts_state(client, register_user):
    host = register_user("host")
    guest = register_user("guest")
    code = client.post("/rooms", headers=host["headers"]).json()["code"]

    with client.websocket_connect(f"/ws/rooms/{code}?token={host['token']}") as ws:
        state = ws.receive_json()
        assert state["type"] == "state"
        assert state["status"] == "waiting"
        assert state["stage"] == 1
        assert [player["name"] for player in state["players"]] == ["host"]
        assert state["you"] == state["players"][0]["id"]

        ws.send_json({"x": 99999, "y": -500, "flip": True})
        update = ws.receive_json()
        while update["type"] == "state" and update["players"][0]["x"] == 120:
            update = ws.receive_json()
        assert update["players"][0]["x"] == 10000
        assert update["players"][0]["y"] == -500
        assert update["players"][0]["flip"] is True

        with client.websocket_connect(f"/ws/rooms/{code}?token={guest['token']}") as ws2:
            joined = ws2.receive_json()
            assert joined["type"] == "state"
            assert {player["name"] for player in joined["players"]} == {"host", "guest"}
            assert joined["status"] == "starting"
