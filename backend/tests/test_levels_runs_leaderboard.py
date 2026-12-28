import pytest

from app.core.database import SessionLocal
from app.models.level import Level


def _start_run(client, user, level_code="hutan-01"):
    response = client.post(
        "/runs", headers=user["headers"], json={"level_code": level_code}
    )
    assert response.status_code == 200, response.text
    return response.json()["run_id"]


def _finish_run(client, user, run_id, *, time_ms=30_000, coins=10, score=0):
    return client.post(
        f"/runs/{run_id}/finish",
        headers=user["headers"],
        json={"time_ms": time_ms, "coins": coins, "score": score},
    )


def test_levels_require_auth_and_return_seed_data(client, register_user):
    assert client.get("/levels").status_code == 401
    user = register_user("alice")
    response = client.get("/levels", headers=user["headers"])
    assert response.status_code == 200
    codes = [level["code"] for level in response.json()]
    assert codes == ["hutan-01", "hutan-02", "hutan-03"]


def test_demo_account_can_login(client):
    response = client.post(
        "/auth/login", json={"username": "demo", "password": "demo1234"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "demo"


def test_create_run_rejects_unknown_and_unpublished_level(client, register_user):
    user = register_user("alice")
    unknown = client.post(
        "/runs", headers=user["headers"], json={"level_code": "tidak-ada"}
    )
    assert unknown.status_code == 404

    with SessionLocal() as db:
        db.add(Level(code="rahasia-01", name="Belum Rilis", is_published=False))
        db.commit()
    unpublished = client.post(
        "/runs", headers=user["headers"], json={"level_code": "rahasia-01"}
    )
    assert unpublished.status_code == 400


def test_creating_new_run_abandons_previous_active_run(client, register_user):
    user = register_user("alice")
    first = _start_run(client, user)
    second = _start_run(client, user)
    assert first != second

    old = _finish_run(client, user, first)
    assert old.status_code == 400
    current = _finish_run(client, user, second)
    assert current.status_code == 200


def test_finish_run_computes_score_on_server(client, register_user):
    user = register_user("alice")
    run_id = _start_run(client, user)

    response = _finish_run(
        client, user, run_id, time_ms=30_000, coins=12, score=9_999_999
    )
    assert response.status_code == 200
    body = response.json()
    # 12 * 10 + (60000 - 30000) // 100 = 420, skor kiriman klien diabaikan.
    assert body["score"] == 420
    assert body["validated"] is True
    assert body["status"] == "finished"

    again = _finish_run(client, user, run_id)
    assert again.status_code == 400

    board = client.get("/leaderboard/hutan-01", headers=user["headers"])
    assert board.status_code == 200
    assert board.json()[0]["score"] == 420
    assert board.json()[0]["username"] == "alice"


def test_finish_run_without_time_bonus_is_clamped_at_zero(client, register_user):
    user = register_user("alice")
    run_id = _start_run(client, user)
    response = _finish_run(
        client, user, run_id, time_ms=120_000, coins=5, score=123
    )
    assert response.status_code == 200
    assert response.json()["score"] == 50


@pytest.mark.parametrize(
    "payload",
    [
        {"time_ms": -1, "coins": 1, "score": 0},
        {"time_ms": 1, "coins": -1, "score": 0},
        {"time_ms": 86_400_001, "coins": 1, "score": 0},
        {"time_ms": 1, "coins": 100_001, "score": 0},
        {"time_ms": 1, "coins": 1, "score": -1},
    ],
)
def test_finish_run_rejects_out_of_range_payload(client, register_user, payload):
    user = register_user("alice")
    run_id = _start_run(client, user)
    response = client.post(
        f"/runs/{run_id}/finish", headers=user["headers"], json=payload
    )
    assert response.status_code == 422


def test_finish_run_is_scoped_to_owner(client, register_user):
    alice = register_user("alice")
    bob = register_user("bob")
    run_id = _start_run(client, alice)
    response = _finish_run(client, bob, run_id)
    assert response.status_code == 404
    # Run milik Alice tetap aktif dan bisa diselesaikan pemiliknya.
    assert _finish_run(client, alice, run_id).status_code == 200


def test_leaderboard_orders_by_score_then_time(client, register_user):
    alice = register_user("alice")
    bob = register_user("bob")
    carol = register_user("carol")

    for user, time_ms, coins in (
        (alice, 50_000, 10),  # 100 + 100 = 200
        (bob, 40_000, 20),  # 200 + 200 = 400
        (carol, 30_000, 20),  # 200 + 300 = 500
    ):
        run_id = _start_run(client, user)
        assert _finish_run(client, user, run_id, time_ms=time_ms, coins=coins).status_code == 200

    response = client.get("/leaderboard/hutan-01", headers=alice["headers"])
    assert response.status_code == 200
    rows = response.json()
    assert [row["username"] for row in rows] == ["carol", "bob", "alice"]
    assert [row["rank"] for row in rows] == [1, 2, 3]
    assert [row["score"] for row in rows] == [500, 400, 200]


def test_leaderboard_requires_auth_and_known_level(client, register_user):
    user = register_user("alice")
    assert client.get("/leaderboard/hutan-01").status_code == 401
    assert (
        client.get("/leaderboard/tidak-ada", headers=user["headers"]).status_code == 404
    )
