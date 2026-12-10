import hmac

from flask import current_app, g, jsonify, render_template, request

from app.api.v1 import api_bp
from app.extensions import db
from app.models.services import Payment, Receipt
from app.services.applications import change_state, issue_receipt
from app.services.payments import MockGateway


def _confirm_payment(payment: Payment, signature: str):
    if payment.status == "paid":
        receipt = payment.receipt
        return jsonify(status="already_paid", receipt={"number": receipt.number}), 200
    if payment.status != "created":
        return jsonify(error=f"Payment is {payment.status}."), 409
    gateway = MockGateway()
    if not gateway.verify_signature(
        payment.gateway_txn_id, payment.id, payment.amount_minor, signature
    ):
        return jsonify(error="Signature verification failed. Payment not confirmed."), 400

    payment.status = "paid"
    receipt = issue_receipt(payment)
    application = payment.application
    if application is not None and application.state == "Payment pending":
        change_state(application, "Paid", note=f"Payment {payment.gateway_txn_id} confirmed")
    db.session.commit()
    return jsonify(status="paid", receipt={"number": receipt.number,
                                           "verify_token": receipt.verify_token}), 200


@api_bp.post("/payments/webhook")
def payments_webhook():
    data = request.get_json(silent=True) or {}
    txn_id = data.get("txn_id") or ""
    signature = data.get("signature") or ""
    payment = db.session.query(Payment).filter(Payment.gateway_txn_id == txn_id).first()
    if payment is None:
        return jsonify(error="Unknown transaction."), 404
    return _confirm_payment(payment, signature)


@api_bp.post("/payments/mock/<txn_id>/complete")
def mock_gateway_complete(txn_id):
    """Stands in for the real gateway's server-to-server confirmation (test mode only)."""
    payment = db.session.query(Payment).filter(Payment.gateway_txn_id == txn_id).first()
    if payment is None:
        return jsonify(error="Unknown transaction."), 404
    signature = MockGateway().sign(payment.gateway_txn_id, payment.id, payment.amount_minor)
    return _confirm_payment(payment, signature)


@api_bp.get("/verify/receipt/<token>")
def verify_receipt_api(token):
    return verify_receipt(token)


def verify_receipt(token):
    receipt = db.session.query(Receipt).filter(Receipt.verify_token == token).first()
    if receipt is None:
        return render_template("public/error.html", code=404, message="Receipt not found."), 404
    payment = db.session.get(Payment, receipt.payment_id)
    service_name = None
    if payment is not None:
        from app.models.services import ServiceApplication

        application = db.session.get(ServiceApplication, payment.application_id)
        service_name = application.service.name_en if application else None
    return render_template(
        "public/receipt_verify.html",
        receipt=receipt,
        payment=payment,
        service_name=service_name,
        paid=payment is not None and payment.status == "paid",
    )


def receipt_qr_svg(payment_id: int) -> str:
    import io
    import qrcode
    import qrcode.image.svg

    base = request.host_url.rstrip("/")
    url = f"{base}/verify/receipt/{token}"
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode()


@api_bp.get("/receipts/<number>/qr")
def receipt_qr(number):
    receipt = db.session.query(Receipt).filter(Receipt.number == number).first()
    if receipt is None:
        return jsonify(error="Receipt not found."), 404
    payment = db.session.get(Payment, receipt.payment_id)
    from app.models.services import ServiceApplication

    application = db.session.get(ServiceApplication, payment.application_id)
    if g.current_user is None:  # noqa
        return jsonify(error="Authentication required."), 401
    if (
        g.current_user.id not in (application.student_user_id, application.institution_applicant_user_id)
        and not g.current_user.is_university_level()
    ):
        return jsonify(error="Not permitted."), 403
    return jsonify(svg=receipt_qr_svg(payment.id), verify_url=f"/verify/receipt/{receipt.verify_token}")
