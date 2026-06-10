"""Structural / negative tests for PayPal + Ifthenpay payment endpoints.

These avoid triggering real charges: PayPal create-order and Multibanco
reference creation produce no charge; MB WAY is NOT exercised with a real
phone number here. Live capture and the Ifthenpay callback (anti-phishing)
require real payment / secret and are validated manually.
"""
import os
import uuid
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

import pymongo

_mc = pymongo.MongoClient(os.environ["MONGO_URL"])
_db = _mc[os.environ["DB_NAME"]]


def _make_enrollment(price_eur=2.5, price_gbp=2.0):
    qid = str(uuid.uuid4())
    _db.quizzes.insert_one({"id": qid, "type": "competition", "name_pt": "TEST_PPI", "name_en": "TEST_PPI",
                            "active": True, "order": 999, "price_eur": price_eur, "price_gbp": price_gbp,
                            "question_order": "ordered"})
    r = requests.post(f"{API}/enrollment/submit", json={
        "quiz_id": qid, "teacher_name": "T", "teacher_email": "test_ppi@example.com",
        "school": "S", "class_name": "C", "num_students": 2, "lang": "pt"})
    r.raise_for_status()
    return qid, r.json()["id"]


def _cleanup(qid):
    enr = _db.enrollments.find_one({"quiz_id": qid})
    if enr:
        _db.payment_transactions.delete_many({"enrollment_id": enr["id"]})
    _db.credentials.delete_many({"quiz_id": qid})
    _db.enrollments.delete_many({"quiz_id": qid})
    _db.quizzes.delete_many({"id": qid})


def test_paypal_create_order_ok():
    qid, eid = _make_enrollment()
    try:
        r = requests.post(f"{API}/payments/enrollment/{eid}/paypal/create-order",
                          json={"origin_url": API, "currency": "eur", "lang": "pt"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["order_id"] and "paypal.com" in d["approve_url"]
        tx = _db.payment_transactions.find_one({"enrollment_id": eid, "provider": "paypal"})
        assert tx and abs(tx["amount"] - 5.0) < 0.01 and tx["currency"] == "eur"
    finally:
        _cleanup(qid)


def test_paypal_create_order_unknown_enrollment():
    r = requests.post(f"{API}/payments/enrollment/does-not-exist/paypal/create-order",
                      json={"origin_url": API, "currency": "eur", "lang": "pt"})
    assert r.status_code == 404


def test_multibanco_reference_ok():
    qid, eid = _make_enrollment()
    try:
        r = requests.post(f"{API}/payments/enrollment/{eid}/ifthenpay/multibanco?lang=pt")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["entity"] and d["reference"] and d["amount"] == "5.00"
        tx = _db.payment_transactions.find_one({"enrollment_id": eid, "provider": "multibanco"})
        assert tx and tx["ifthenpay_order_id"]
    finally:
        _cleanup(qid)


def test_multibanco_zero_price():
    qid, eid = _make_enrollment(price_eur=0, price_gbp=0)
    try:
        r = requests.post(f"{API}/payments/enrollment/{eid}/ifthenpay/multibanco?lang=pt")
        assert r.status_code == 400
    finally:
        _cleanup(qid)


def test_ifthenpay_callback_rejects_bad_key():
    # No anti-phishing key configured (or wrong) -> 403
    r = requests.get(f"{API}/webhook/ifthenpay", params={"key": "wrong", "orderId": "123"})
    assert r.status_code == 403


def test_mbway_status_unknown_request():
    r = requests.get(f"{API}/payments/ifthenpay/mbway/status/nonexistent")
    assert r.status_code == 404
