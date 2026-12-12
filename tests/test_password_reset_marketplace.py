from password_reset_marketplace import InfraiClient, OrderHandoff, ResetRequest, run_reset_flow


class FakeClient(InfraiClient):
    def __init__(self):
        self.calls = []

    def request_password_reset(self, request):
        self.calls.append(("reset", request.email))
        return {"ok": True, "data": {}}

    def send_buyer_update(self, order, reset_link):
        self.calls.append(("email", order.order_id, reset_link))
        return {"ok": True, "data": {"message_id": "msg-1"}}


def test_handoff_decides_when_reset_link_is_sent():
    client = FakeClient()
    order = OrderHandoff("order-1", "asset-1", "buyer@example.com", True)

    result = run_reset_flow(client, ResetRequest(order.buyer_email), order, "https://market.example/reset/token")

    assert result == {"sent": True, "message_id": "msg-1"}
    assert client.calls == [
        ("reset", "buyer@example.com"),
        ("email", "order-1", "https://market.example/reset/token"),
    ]


def test_pending_handoff_does_not_send_email():
    client = FakeClient()
    order = OrderHandoff("order-2", "asset-2", "buyer@example.com", False)

    assert run_reset_flow(client, ResetRequest(order.buyer_email), order, "https://market.example/reset/token") == {
        "sent": False,
        "reason": "handoff_pending",
    }
    assert client.calls == []
