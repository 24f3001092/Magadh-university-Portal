"""Payment gateway interface.

The portal never stores card data. A gateway implements `create_payment` and
`verify_signature`; payment confirmation happens ONLY through the signed server
webhook, which is idempotent.
"""
import hashlib
import hmac
import uuid

from flask import current_app


class PaymentGatewayError(Exception):
    pass


class MockGateway:
    name = "mock"

    def create_payment(self, payment) -> dict:
        base = current_app.config.get("MOCK_GATEWAY_URL", "/payments/mock")
        return {
            "gateway": self.name,
            "pay_url": f"{base}/{payment.gateway_txn_id}",
        }

    def sign(self, txn_id: str, payment_id: int, amount_minor: int) -> str:
        secret = current_app.config["PAYMENT_WEBHOOK_SECRET"].encode()
        payload = f"{txn_id}|{payment_id}|{amount_minor}"
        return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()

    def verify_signature(self, txn_id: str, payment_id: int, amount_minor: int, signature: str) -> bool:
        return hmac.compare_digest(self.sign(txn_id, payment_id, amount_minor), signature or "")


def new_txn_id() -> str:
    return f"MOCK-{uuid.uuid4().hex[:18].upper()}"
