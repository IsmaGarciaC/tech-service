from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.modules.work_orders import service
from app.modules.work_orders.models import WorkOrder
from app.modules.work_orders.schemas import WorkOrderStatus

ORDERS = "/api/v1/work-orders"
MAX_ID = 2**63 - 1
STATES = ["pending", "in_progress", "ready", "delivered"]


def create_device(client: TestClient) -> tuple[int, int]:
    customer = client.post("/api/v1/customers", json={"name": "Demo", "phone": "000"})
    assert customer.status_code == 201
    customer_id = customer.json()["id"]
    device = client.post(
        "/api/v1/devices", json={"customer_id": customer_id, "device_type": "Laptop"}
    )
    assert device.status_code == 201
    return customer_id, device.json()["id"]


def create_order(client: TestClient, device_id: int) -> dict:
    response = client.post(
        ORDERS, json={"device_id": device_id, "problem_description": " No enciende "}
    )
    assert response.status_code == 201
    return response.json()


def test_full_lifecycle_notes_and_history(client: TestClient) -> None:
    customer, device = create_device(client)
    before = datetime.now(UTC)
    order = create_order(client, device)
    path = f"{ORDERS}/{order['id']}"
    assert order == {
        "id": order["id"],
        "device_id": device,
        "problem_description": "No enciende",
        "status": "pending",
        "technician_notes": None,
        "created_at": order["created_at"],
        "delivered_at": None,
    }
    created_at = datetime.fromisoformat(order["created_at"])
    assert before <= created_at <= datetime.now(UTC)
    assert created_at.utcoffset().total_seconds() == 0
    for notes in [" Revisar fuente ", None, ""]:
        response = client.patch(path, json={"technician_notes": notes})
        assert response.status_code == 200
        order["technician_notes"] = notes.strip() if notes is not None else None
        assert response.json() == order
        assert client.patch(path, json={}).json() == order
        assert client.get(path).json() == order

    for state in STATES[1:]:
        response = client.patch(f"{path}/status", json={"status": state})
        assert response.status_code == 200
        updated = response.json()
        assert updated["status"] == state
        assert updated["created_at"] == order["created_at"]
        if state == "delivered":
            delivered_at = datetime.fromisoformat(updated["delivered_at"])
            assert created_at <= delivered_at <= datetime.now(UTC)
            assert delivered_at.utcoffset().total_seconds() == 0
        else:
            assert updated["delivered_at"] is None
        order = updated
        assert client.get(path).json() == order

    history = client.get(ORDERS, params={"customer_id": customer})
    assert history.status_code == 200
    assert history.json() == [order]
    assert client.delete(path).status_code == 405


def test_every_status_transition(client: TestClient) -> None:
    _, device = create_device(client)
    for index, current in enumerate(STATES):
        for target in STATES:
            order = create_order(client, device)
            path = f"{ORDERS}/{order['id']}"
            for state in STATES[1 : index + 1]:
                advanced = client.patch(f"{path}/status", json={"status": state})
                assert advanced.status_code == 200
                order = advanced.json()
            response = client.patch(f"{path}/status", json={"status": target})
            if index < 3 and target == STATES[index + 1]:
                assert response.status_code == 200
                assert response.json()["status"] == target
            else:
                assert response.status_code == 409
                assert response.json() == {
                    "detail": f"Cannot transition from {current} to {target}"
                }
                assert client.get(path).json() == order


def test_filters_pagination_and_stable_newest_first_order(
    client: TestClient, engine: Engine
) -> None:
    owner, first = create_device(client)
    _, other = create_device(client)
    response = client.post(
        "/api/v1/devices", json={"customer_id": owner, "device_type": "PC"}
    )
    assert response.status_code == 201
    second = response.json()["id"]
    devices = [first, other, second] * 8
    orders = [create_order(client, device) for device in devices]
    for order in orders[::2]:
        response = client.patch(
            f"{ORDERS}/{order['id']}/status", json={"status": "in_progress"}
        )
        assert response.status_code == 200
    # Equal timestamps require the secondary ID ordering to be deterministic.
    with engine.begin() as db:
        db.execute(text("UPDATE work_orders SET created_at = '2026-11-01T00:00:00Z'"))
        db.execute(
            text(
                "UPDATE work_orders SET created_at = '2026-11-02T00:00:00Z' "
                "WHERE id = :id"
            ),
            {"id": orders[0]["id"]},
        )
    newest = [orders[0], *reversed(orders[1:])]
    first_page = client.get(ORDERS)
    assert first_page.status_code == 200
    assert [row["id"] for row in first_page.json()] == [
        row["id"] for row in newest[:20]
    ]
    for params, matching in [
        ({"customer_id": owner}, {first, second}),
        ({"device_id": first}, {first}),
        ({"customer_id": owner, "device_id": second}, {second}),
        ({"customer_id": owner, "device_id": other}, set()),
    ]:
        response = client.get(ORDERS, params={**params, "limit": 2, "offset": 1})
        expected = [row["id"] for row in newest if row["device_id"] in matching][1:3]
        assert response.status_code == 200
        assert [row["id"] for row in response.json()] == expected
    active_ids = {order["id"] for order in orders[::2]}
    response = client.get(
        ORDERS,
        params={"status": "in_progress", "customer_id": owner, "limit": 2, "offset": 1},
    )
    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [
        row["id"]
        for row in newest
        if row["id"] in active_ids and row["device_id"] in {first, second}
    ][1:3]
    for params in [{"device_id": MAX_ID}, {"customer_id": MAX_ID}, {"status": "ready"}]:
        response = client.get(ORDERS, params=params)
        assert response.status_code == 200
        assert response.json() == []


def test_missing_resources(client: TestClient) -> None:
    response = client.post(
        ORDERS, json={"device_id": MAX_ID, "problem_description": "No enciende"}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Device not found"}
    assert client.get(ORDERS).json() == []
    path = f"{ORDERS}/{MAX_ID}"
    for response in [
        client.get(path),
        client.patch(path, json={}),
        client.patch(f"{path}/status", json={"status": "in_progress"}),
    ]:
        assert response.status_code == 404
        assert response.json() == {"detail": "Work order not found"}


def test_invalid_writes_do_not_change_order(client: TestClient) -> None:
    _, device = create_device(client)
    order = create_order(client, device)
    path = f"{ORDERS}/{order['id']}"
    payload = {"device_id": device, "problem_description": "No enciende"}
    for invalid in [
        {},
        {"device_id": device},
        {"problem_description": "No enciende"},
        payload | {"device_id": True},
        payload | {"device_id": str(device)},
        payload | {"device_id": 0},
        payload | {"device_id": MAX_ID + 1},
        payload | {"problem_description": " \t\n "},
        payload | {"problem_description": None},
        payload | {"problem_description": "x\0y"},
    ]:
        assert client.post(ORDERS, json=invalid).status_code == 422
    for field, value in [
        ("id", order["id"]),
        ("device_id", device),
        ("problem_description", "Changed"),
        ("status", "ready"),
        ("created_at", "2026-11-01T00:00:00Z"),
        ("delivered_at", None),
        ("unknown", "x"),
    ]:
        if field not in payload:
            assert client.post(ORDERS, json=payload | {field: value}).status_code == 422
        assert client.patch(path, json={field: value}).status_code == 422
    assert (
        client.post(ORDERS, json=payload | {"technician_notes": None}).status_code
        == 422
    )
    assert client.patch(path, json={"technician_notes": "x\0y"}).status_code == 422
    assert client.patch(path, json={"technician_notes": 123}).status_code == 422
    for invalid in [
        {},
        {"status": None},
        {"status": "unknown"},
        {"status": "ready", "id": 1},
    ]:
        assert client.patch(f"{path}/status", json=invalid).status_code == 422
    assert client.get(path).json() == order
    assert client.get(ORDERS).json() == [order]


def test_invalid_paths_and_filters(client: TestClient) -> None:
    for invalid_id in [0, -1, MAX_ID + 1, "abc"]:
        path = f"{ORDERS}/{invalid_id}"
        assert client.get(path).status_code == 422
        assert client.patch(path, json={}).status_code == 422
        assert (
            client.patch(f"{path}/status", json={"status": "ready"}).status_code == 422
        )
        for field in ["customer_id", "device_id"]:
            assert client.get(ORDERS, params={field: invalid_id}).status_code == 422
    for params in [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"offset": MAX_ID + 1},
        {"status": "unknown"},
        {"unknown": "x"},
    ]:
        assert client.get(ORDERS, params=params).status_code == 422


def test_concurrent_status_changes_recheck_the_locked_state(
    client: TestClient, engine: Engine
) -> None:
    _, device = create_device(client)
    order = create_order(client, device)
    barrier = Barrier(2)

    def advance() -> str:
        with Session(engine, expire_on_commit=False) as db:
            # Both callers cache pending before either attempts the transition.
            cached = db.get(WorkOrder, order["id"])
            assert cached.status == "pending"
            barrier.wait(timeout=5)
            try:
                result = service.change_status(
                    db, order["id"], WorkOrderStatus.IN_PROGRESS
                )
            except service.InvalidStatusTransition:
                assert not db.in_transaction()
                return "conflict"
            assert result.status == "in_progress"
            return "advanced"

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(advance) for _ in range(2)]
        assert sorted(future.result(timeout=10) for future in futures) == [
            "advanced",
            "conflict",
        ]
    assert client.get(f"{ORDERS}/{order['id']}").json()["status"] == "in_progress"
