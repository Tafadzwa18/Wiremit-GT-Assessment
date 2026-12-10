import pytest

# POST /transfers
def test_create_transfer_returns_201_with_fee_and_total(client, seed):
    res = client.post(
        "/transfers",
        json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": 100},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["customerId"] == seed["alice"]
    assert body["recipientId"] == seed["alice_r"]
    assert body["recipientName"] == "Chipo Moyo"
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["currency"] == "USD"
    assert body["status"] == "PENDING"
    assert body["id"] > 0 and body["createdAt"]

    # And it was really saved.
    assert client.get(f"/transfers/{body['id']}").json() == body


@pytest.mark.parametrize(
    "amount, fee, total",
    [
        (10, "2.00", "12.00"),           # minimum amount, minimum fee
        ("66.67", "2.00", "68.67"),      # amount as a string
        (66.67, "2.00", "68.67"),        # float in JSON is not distorted
        (1000, "30.00", "1030.00"),      # maximum amount
        ("75.50", "2.27", "77.77"),      # half a cent rounds up
    ],
)
def test_create_transfer_fee_cases(client, seed, amount, fee, total):
    res = client.post(
        "/transfers",
        json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": amount},
    )
    assert res.status_code == 201, res.text
    assert (res.json()["fee"], res.json()["total"]) == (fee, total)


@pytest.mark.parametrize(
    "amount, expected_message",
    [
        (9.99, "between USD 10.00 and USD 1000.00"),
        (1000.01, "between USD 10.00 and USD 1000.00"),
        (0, "between USD 10.00 and USD 1000.00"),
        (-50, "between USD 10.00 and USD 1000.00"),
        ("12.345", "at most 2 decimal places"),
        ("abc", "amount"),
        (None, "amount must be a number"),
        (True, "amount must be a number"),
        ("NaN", "finite"),
    ],
)
def test_create_transfer_rejects_bad_amount(client, seed, amount, expected_message):
    res = client.post(
        "/transfers",
        json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": amount},
    )
    assert res.status_code == 400
    body = res.json()
    assert body["error"] == "VALIDATION_ERROR"
    assert expected_message in body["message"]
    assert body["details"][0]["field"] == "amount"


def test_create_transfer_missing_fields(client):
    res = client.post("/transfers", json={"amount": 100})
    assert res.status_code == 400
    fields = {d["field"] for d in res.json()["details"]}
    assert fields == {"customerId", "recipientId"}


@pytest.mark.parametrize("bad_id", ["1", 0, -1, 1.5, True])
def test_create_transfer_rejects_bad_ids(client, seed, bad_id):
    res = client.post(
        "/transfers", json={"customerId": bad_id, "recipientId": seed["alice_r"], "amount": 100}
    )
    assert res.status_code == 400
    assert res.json()["details"][0]["field"] == "customerId"


def test_create_transfer_rejects_unknown_fields(client, seed):
    res = client.post(
        "/transfers",
        json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": 100, "fee": 0},
    )
    assert res.status_code == 400


def test_create_transfer_rejects_malformed_json(client):
    res = client.post(
        "/transfers", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert res.status_code == 400


def test_create_transfer_unknown_customer(client, seed):
    res = client.post(
        "/transfers", json={"customerId": 9999, "recipientId": seed["alice_r"], "amount": 100}
    )
    assert res.status_code == 400
    assert res.json()["message"] == "Customer 9999 does not exist."


def test_create_transfer_to_another_customers_recipient(client, seed):
    res = client.post(
        "/transfers",
        json={"customerId": seed["alice"], "recipientId": seed["bob_r"], "amount": 100},
    )
    assert res.status_code == 400
    assert "is not one of customer" in res.json()["message"]
    # Nothing was saved.
    assert client.get(f"/customers/{seed['alice']}/transfers").json() == []



# GET /transfers/{id}
def test_get_transfer_not_found(client, seed):
    res = client.get("/transfers/424242")
    assert res.status_code == 404
    assert res.json() == {"error": "NOT_FOUND", "message": "Transfer 424242 does not exist."}


def test_get_transfer_non_numeric_id(client):
    assert client.get("/transfers/abc").status_code == 400



# PATCH /transfers/{id}/cancel
def test_cancel_pending_transfer(client, seed):
    created = client.post(
        "/transfers", json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": 50}
    ).json()

    res = client.patch(f"/transfers/{created['id']}/cancel")
    assert res.status_code == 200
    assert res.json()["status"] == "CANCELLED"
    assert client.get(f"/transfers/{created['id']}").json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409(client, seed):
    created = client.post(
        "/transfers", json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": 50}
    ).json()
    client.patch(f"/transfers/{created['id']}/cancel")

    res = client.patch(f"/transfers/{created['id']}/cancel")
    assert res.status_code == 409
    assert res.json()["error"] == "CONFLICT"
    assert "CANCELLED" in res.json()["message"]


@pytest.mark.parametrize("status", ["PAID", "FAILED"])
def test_cannot_cancel_finished_transfer(client, seed, add_transfer, status):
    transfer_id = add_transfer(seed["alice"], seed["alice_r"], status=status)
    res = client.patch(f"/transfers/{transfer_id}/cancel")
    assert res.status_code == 409
    assert client.get(f"/transfers/{transfer_id}").json()["status"] == status


def test_cancel_unknown_transfer_returns_404(client, seed):
    assert client.patch("/transfers/424242/cancel").status_code == 404


# GET /customers/{id}/transfers
def test_customer_transfers_newest_first(client, seed, add_transfer):
    oldest = add_transfer(seed["alice"], seed["alice_r"], status="PAID", hours_ago=48)
    middle = add_transfer(seed["alice"], seed["alice_r"], status="FAILED", hours_ago=5)
    newest = client.post(
        "/transfers", json={"customerId": seed["alice"], "recipientId": seed["alice_r"], "amount": 20}
    ).json()["id"]
    add_transfer(seed["bob"], seed["bob_r"])  # someone else's: must not appear

    res = client.get(f"/customers/{seed['alice']}/transfers")
    assert res.status_code == 200
    assert [t["id"] for t in res.json()] == [newest, middle, oldest]


@pytest.mark.parametrize("query", ["PAID", "paid", " Paid "])
def test_customer_transfers_status_filter(client, seed, add_transfer, query):
    paid = add_transfer(seed["alice"], seed["alice_r"], status="PAID")
    add_transfer(seed["alice"], seed["alice_r"], status="PENDING")

    res = client.get(f"/customers/{seed['alice']}/transfers", params={"status": query})
    assert res.status_code == 200
    assert [t["id"] for t in res.json()] == [paid]


def test_customer_transfers_invalid_status(client, seed):
    res = client.get(f"/customers/{seed['alice']}/transfers", params={"status": "LOST"})
    assert res.status_code == 400
    assert "PENDING, PAID, FAILED, CANCELLED" in res.json()["message"]


def test_customer_with_no_transfers_gets_empty_list(client, seed):
    res = client.get(f"/customers/{seed['carol']}/transfers")
    assert res.status_code == 200
    assert res.json() == []


def test_unknown_customer_transfers_returns_404(client, seed):
    assert client.get("/customers/9999/transfers").status_code == 404


# --------------------------------------------------------------------------- #
# Extras used by the web / mobile apps
# --------------------------------------------------------------------------- #
def test_list_customers_and_recipients(client, seed):
    names = [c["fullName"] for c in client.get("/customers").json()]
    assert names == ["Nyasha Mutasa", "Rudo Chikwanha", "Tendai Moyo"]

    recipients = client.get(f"/customers/{seed['alice']}/recipients").json()
    assert [r["fullName"] for r in recipients] == ["Chipo Moyo"]
    assert client.get("/customers/9999/recipients").status_code == 404
