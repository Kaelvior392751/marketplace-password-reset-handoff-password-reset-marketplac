"""Marketplace password reset flow with seller and order context."""

from dataclasses import dataclass
import argparse
import json
import os
import time
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ResetRequest:
    email: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    seller_asset_id: str
    buyer_email: str
    handed_to_buyer: bool


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(
        self,
        key: str,
        base_url: str = "https://api.infrai.cc",
        transport: Callable[[Request], Any] | None = None,
    ):
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.transport = transport or urlopen

    def _request(self, method: str, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.transport(request) as response:
                    status = getattr(response, "status", 200)
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        error = envelope.get("error") or {}
                        raise InfraiError(str(error.get("code", "request_rejected")), error, status)
                    return envelope
            except HTTPError as exc:
                envelope = json.loads(exc.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error") or {}
                    if exc.code == 429 and attempt < 2:
                        delay = float(exc.headers.get("Retry-After", 2**attempt))
                        time.sleep(delay)
                        continue
                    raise InfraiError(str(error.get("code", "request_rejected")), error, exc.code) from exc
                return envelope
            except URLError as exc:
                raise RuntimeError("network request failed") from exc
        raise RuntimeError("request retry budget exhausted")

    def request_password_reset(self, request: ResetRequest) -> Mapping[str, Any]:
        return self._request("POST", "/v1/auth/password/reset_request", {"email": request.email})

    def send_buyer_update(self, order: OrderHandoff, reset_link: str) -> Mapping[str, Any]:
        body = (
            f"Order {order.order_id} is ready for handoff of seller asset "
            f"{order.seller_asset_id}. Reset your marketplace password here: {reset_link}"
        )
        return self._request(
            "POST",
            "/v1/email/send",
            {"to": order.buyer_email, "subject": "Marketplace account reset", "body": body},
        )


def run_reset_flow(
    client: InfraiClient, request: ResetRequest, order: OrderHandoff, reset_link: str
) -> Mapping[str, Any]:
    """Reset the account and notify the buyer only after an order handoff."""
    if not order.handed_to_buyer or not order.seller_asset_id:
        return {"sent": False, "reason": "handoff_pending"}
    client.request_password_reset(request)
    result = client.send_buyer_update(order, reset_link)
    return {"sent": True, "message_id": result["data"]["message_id"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the marketplace password reset flow")
    parser.add_argument("--recipient", required=True, help="Buyer email address for the reset and update")
    args = parser.parse_args()
    key = os.environ["INFRAI_API_KEY"]
    client = InfraiClient(key)
    order = OrderHandoff("order-1042", "asset-77", args.recipient, True)
    result = run_reset_flow(client, ResetRequest(order.buyer_email), order, "https://market.example/reset/ready")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
