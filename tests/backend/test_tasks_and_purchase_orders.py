"""
Tests for task and purchase-order endpoints.

Both resources are stored in memory, so tests create what they need and
use unique data instead of assuming the lists start empty.
"""
import pytest


@pytest.fixture
def po_payload():
    """A valid purchase-order request body (backlog_item_id is filled in per test)."""
    return {
        "supplier_name": "Acme Components",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-01",
        "notes": "Rush order",
    }


def _backlog_item_without_po(client):
    """Find a backlog item that has no purchase order yet."""
    items = client.get("/api/backlog").json()
    for item in items:
        if not item["has_purchase_order"]:
            return item
    pytest.skip("every backlog item already has a purchase order")


class TestTasksEndpoints:
    """Test suite for /api/tasks."""

    def test_get_tasks_returns_list(self, client):
        """Test getting tasks returns a list (not a 404)."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task returns it with an id and pending status."""
        response = client.post(
            "/api/tasks",
            json={"title": "Check pallet counts", "priority": "high", "dueDate": "2025-10-10"},
        )
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], int)
        assert task["title"] == "Check pallet counts"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-10"
        assert task["status"] == "pending"

        # It should now appear in the list
        listed = client.get("/api/tasks").json()
        assert any(t["id"] == task["id"] for t in listed)

    def test_create_task_ids_are_unique_and_avoid_mock_ids(self, client):
        """Test API task ids do not collide with the client's small mock ids."""
        body = {"title": "A", "priority": "low", "dueDate": "2025-10-10"}
        first = client.post("/api/tasks", json=body).json()
        second = client.post("/api/tasks", json=body).json()
        assert first["id"] != second["id"]
        assert first["id"] >= 1000

    def test_create_task_missing_fields(self, client):
        """Test creating a task without a title or due date fails validation."""
        response = client.post("/api/tasks", json={"priority": "low"})
        assert response.status_code == 422

    def test_toggle_task_flips_status(self, client):
        """Test PATCH toggles between pending and completed."""
        task = client.post(
            "/api/tasks", json={"title": "Toggle me", "priority": "low", "dueDate": "2025-10-10"}
        ).json()

        done = client.patch(f"/api/tasks/{task['id']}")
        assert done.status_code == 200
        assert done.json()["status"] == "completed"

        back = client.patch(f"/api/tasks/{task['id']}")
        assert back.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task = client.post(
            "/api/tasks", json={"title": "Delete me", "priority": "low", "dueDate": "2025-10-10"}
        ).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200

        listed = client.get("/api/tasks").json()
        assert all(t["id"] != task["id"] for t in listed)

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/987654")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/987654")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for /api/purchase-orders."""

    def test_create_and_get_purchase_order(self, client, po_payload):
        """Test creating a PO and fetching it by backlog item id."""
        item = _backlog_item_without_po(client)

        response = client.post(
            "/api/purchase-orders", json={**po_payload, "backlog_item_id": item["id"]}
        )
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == item["id"]
        assert po["supplier_name"] == "Acme Components"
        assert po["quantity"] == 350
        assert po["status"] == "Pending"
        assert po["id"].startswith("PO-")
        assert "-" in po["created_date"]

        fetched = client.get(f"/api/purchase-orders/{item['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == po["id"]

    def test_backlog_reflects_new_purchase_order(self, client, po_payload):
        """Test /api/backlog exposes purchase_order_id once a PO exists."""
        item = _backlog_item_without_po(client)
        assert item["purchase_order_id"] is None

        po = client.post(
            "/api/purchase-orders", json={**po_payload, "backlog_item_id": item["id"]}
        ).json()

        updated = next(i for i in client.get("/api/backlog").json() if i["id"] == item["id"])
        assert updated["has_purchase_order"] is True
        assert updated["purchase_order_id"] == po["id"]

    def test_duplicate_purchase_order_rejected(self, client, po_payload):
        """Test a second PO for the same backlog item is a conflict."""
        item = _backlog_item_without_po(client)
        body = {**po_payload, "backlog_item_id": item["id"]}

        assert client.post("/api/purchase-orders", json=body).status_code == 201
        second = client.post("/api/purchase-orders", json=body)
        assert second.status_code == 409
        assert "already exists" in second.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client, po_payload):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post(
            "/api/purchase-orders", json={**po_payload, "backlog_item_id": "does-not-exist"}
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_invalid_numbers(self, client, po_payload):
        """Test a non-positive quantity or negative cost is rejected."""
        item = _backlog_item_without_po(client)
        bad_qty = client.post(
            "/api/purchase-orders",
            json={**po_payload, "backlog_item_id": item["id"], "quantity": 0},
        )
        assert bad_qty.status_code == 400

        bad_cost = client.post(
            "/api/purchase-orders",
            json={**po_payload, "backlog_item_id": item["id"], "unit_cost": -1},
        )
        assert bad_cost.status_code == 400

    def test_create_purchase_order_missing_fields(self, client):
        """Test creating a PO without required fields fails validation."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": "1"})
        assert response.status_code == 422

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a PO for a backlog item that has none."""
        response = client.get("/api/purchase-orders/does-not-exist")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
