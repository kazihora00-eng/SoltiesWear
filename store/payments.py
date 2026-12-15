"""
Payment gateway helpers for Solties Wear.

eSewa ePay v2 and Khalti KPG-2 are server-to-server initiated and verified.
Fonepay Checkout requires merchant/bank-issued integration credentials and
the exact integration profile supplied to the merchant; it is intentionally
not simulated here.
"""
import base64
import hashlib
import hmac
import os
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings


class PaymentGatewayError(Exception):
    pass


def _env(name, default=""):
    return os.getenv(name, default).strip()


def _amount_text(amount):
    return f"{Decimal(amount):.2f}"


def _signature(message, secret):
    digest = hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(digest).decode("ascii")


def esewa_configured():
    return all(_env(k) for k in ("ESEWA_PRODUCT_CODE", "ESEWA_SECRET_KEY"))


def khalti_configured():
    return bool(_env("KHALTI_SECRET_KEY"))


def esewa_form_data(order, request):
    if not esewa_configured():
        raise PaymentGatewayError("eSewa Merchant credentials सेट गरिएको छैन।")
    code = _env("ESEWA_PRODUCT_CODE")
    secret = _env("ESEWA_SECRET_KEY")
    transaction_uuid = order.payment_reference
    amount = _amount_text(order.total)
    fields = {
        "amount": amount,
        "tax_amount": "0",
        "total_amount": amount,
        "transaction_uuid": transaction_uuid,
        "product_code": code,
        "product_service_charge": "0",
        "product_delivery_charge": "0",
        "success_url": request.build_absolute_uri("/payments/esewa/success/"),
        "failure_url": request.build_absolute_uri("/payments/esewa/failure/"),
        "signed_field_names": "total_amount,transaction_uuid,product_code",
    }
    message = (
        f"total_amount={fields['total_amount']},"
        f"transaction_uuid={fields['transaction_uuid']},"
        f"product_code={fields['product_code']}"
    )
    fields["signature"] = _signature(message, secret)
    sandbox = _env("ESEWA_ENV", "sandbox").lower() != "live"
    fields["action"] = (
        "https://rc-epay.esewa.com.np/api/epay/main/v2/form"
        if sandbox else
        "https://epay.esewa.com.np/api/epay/main/v2/form"
    )
    return fields


def verify_esewa_response(encoded_data, order):
    if not esewa_configured():
        raise PaymentGatewayError("eSewa credentials उपलब्ध छैनन्।")
    try:
        raw = base64.b64decode(encoded_data, validate=True)
        import json
        payload = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise PaymentGatewayError("eSewa response पढ्न सकिएन।") from exc

    signed_names = payload.get("signed_field_names", "")
    if not signed_names or "signature" not in payload:
        raise PaymentGatewayError("eSewa response मा signature छैन।")
    message = ",".join(f"{name}={payload.get(name, '')}" for name in signed_names.split(","))
    expected = _signature(message, _env("ESEWA_SECRET_KEY"))
    if not hmac.compare_digest(expected, payload.get("signature", "")):
        raise PaymentGatewayError("eSewa signature verification असफल भयो।")

    if payload.get("status") != "COMPLETE":
        raise PaymentGatewayError("eSewa payment पूरा भएको छैन।")
    if payload.get("transaction_uuid") != order.payment_reference:
        raise PaymentGatewayError("eSewa transaction reference मिलेन।")
    if payload.get("product_code") != _env("ESEWA_PRODUCT_CODE"):
        raise PaymentGatewayError("eSewa merchant code मिलेन।")
    try:
        paid_amount = Decimal(str(payload.get("total_amount", "")).replace(",", ""))
    except InvalidOperation as exc:
        raise PaymentGatewayError("eSewa amount अमान्य छ।") from exc
    if paid_amount != order.total:
        raise PaymentGatewayError("eSewa payment amount Order total सँग मिलेन।")

    sandbox = _env("ESEWA_ENV", "sandbox").lower() != "live"
    status_url = (
        "https://rc.esewa.com.np/api/epay/transaction/status/"
        if sandbox else
        "https://esewa.com.np/api/epay/transaction/status/"
    )
    try:
        response = requests.get(status_url, params={
            "product_code": _env("ESEWA_PRODUCT_CODE"),
            "total_amount": _amount_text(order.total),
            "transaction_uuid": order.payment_reference,
        }, timeout=20)
        response.raise_for_status()
        result = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PaymentGatewayError("eSewa बाट transaction status जाँच्न सकिएन।") from exc

    if result.get("status") != "COMPLETE":
        raise PaymentGatewayError("eSewa ले payment COMPLETE पुष्टि गरेन।")
    if result.get("transaction_uuid") != order.payment_reference:
        raise PaymentGatewayError("eSewa status reference मिलेन।")
    return str(payload.get("transaction_code") or order.payment_reference)


def initiate_khalti(order, request):
    if not khalti_configured():
        raise PaymentGatewayError("Khalti Merchant Secret Key सेट गरिएको छैन।")
    sandbox = _env("KHALTI_ENV", "sandbox").lower() != "live"
    base = "https://dev.khalti.com/api/v2" if sandbox else "https://khalti.com/api/v2"
    payload = {
        "return_url": request.build_absolute_uri("/payments/khalti/return/"),
        "website_url": request.build_absolute_uri("/"),
        "amount": int(order.total * 100),
        "purchase_order_id": str(order.pk),
        "purchase_order_name": f"Solties Wear Order {order.pk}",
        "customer_info": {
            "name": order.customer_name,
            "email": order.email or "customer@soltieswear.com",
            "phone": order.phone,
        },
    }
    try:
        response = requests.post(
            f"{base}/epayment/initiate/",
            json=payload,
            headers={"Authorization": f"Key {_env('KHALTI_SECRET_KEY')}",
                     "Content-Type": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PaymentGatewayError("Khalti payment सुरु गर्न सकिएन।") from exc
    if not data.get("pidx") or not data.get("payment_url"):
        raise PaymentGatewayError("Khalti बाट payment URL प्राप्त भएन।")
    return data["pidx"], data["payment_url"]


def verify_khalti(pidx, order):
    if not khalti_configured():
        raise PaymentGatewayError("Khalti Merchant Secret Key सेट गरिएको छैन।")
    sandbox = _env("KHALTI_ENV", "sandbox").lower() != "live"
    base = "https://dev.khalti.com/api/v2" if sandbox else "https://khalti.com/api/v2"
    try:
        response = requests.post(
            f"{base}/epayment/lookup/",
            json={"pidx": pidx},
            headers={"Authorization": f"Key {_env('KHALTI_SECRET_KEY')}",
                     "Content-Type": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PaymentGatewayError("Khalti payment status जाँच्न सकिएन।") from exc

    if data.get("status") != "Completed":
        raise PaymentGatewayError(f"Khalti payment status: {data.get('status', 'Unknown')}")
    if str(data.get("pidx")) != str(pidx):
        raise PaymentGatewayError("Khalti pidx reference मिलेन।")
    if int(data.get("total_amount", -1)) != int(order.total * 100):
        raise PaymentGatewayError("Khalti payment amount Order total सँग मिलेन।")
    return str(data.get("transaction_id") or pidx)
