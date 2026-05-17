"""Integration tests for POST /chat — covers all 8 required scenarios."""
from __future__ import annotations


def _post(client, user_id: str, message: str):
    r = client.post("/chat", json={"user_id": user_id, "message": message})
    assert r.status_code == 200, r.text
    return r.json()


# ----------------------------------------------------------------------
# 1. Product suggestion / recommendation
# ----------------------------------------------------------------------

def test_recommendation_with_full_profile_matches_eligible_products(client):
    body = _post(
        client,
        "user_rec",
        "I'm 28, earn 60000 a month and my credit score is 720. "
        "What can you recommend?",
    )
    # 28y / 60k income / 720 score → eligible for all 3 products.
    assert set(body["matched_products"]) == {"travel_card", "cashback_card", "personal_loan"}
    assert body["requires_more_info"] is False
    assert body["missing_fields"] == []
    assert "travel" in body["reply"].lower() or "cashback" in body["reply"].lower()


# ----------------------------------------------------------------------
# 2. Eligibility with missing fields
# ----------------------------------------------------------------------

def test_eligibility_check_requests_only_missing_fields(client):
    body = _post(client, "user_missing", "Am I eligible for the personal loan?")
    assert body["requires_more_info"] is True
    # personal_loan requires income + credit_score; age is NOT required.
    assert set(body["missing_fields"]) == {"monthly_income", "credit_score"}
    assert "age" not in body["missing_fields"]
    assert body["matched_products"] == []
    assert "monthly_income" in body["reply"] and "credit_score" in body["reply"]


# ----------------------------------------------------------------------
# 3. Multi-turn memory
# ----------------------------------------------------------------------

def test_multi_turn_memory_accumulates_profile(client):
    uid = "user_multi"
    # Turn 1: provide age only.
    t1 = _post(client, uid, "I am 30 years old")
    assert t1["requires_more_info"] is False or "monthly_income" in t1["missing_fields"]

    # Turn 2: provide income only — backend should remember the age.
    t2 = _post(client, uid, "My monthly income is 70000")
    # Travel + Cashback now satisfy age+income; loan still needs credit score.
    assert "age" not in t2["missing_fields"]

    # Turn 3: ask for eligibility — only credit_score should remain missing
    # (because age + income are remembered).
    t3 = _post(client, uid, "Am I eligible for any of your products?")
    assert "age" not in t3["missing_fields"]
    assert "monthly_income" not in t3["missing_fields"]
    # We can already qualify for travel + cashback without a credit score.
    assert "travel_card" in t3["matched_products"]
    assert "cashback_card" in t3["matched_products"]


# ----------------------------------------------------------------------
# 4. Negative eligibility
# ----------------------------------------------------------------------

def test_negative_eligibility_for_travel_card_low_income(client):
    body = _post(
        client,
        "user_low",
        "I'm 25, my income is 20000. Am I eligible for the travel card?",
    )
    assert body["requires_more_info"] is False
    assert "travel_card" not in body["matched_products"]
    # Reply must mention the failure reason from grounded facts.
    assert "50,000" in body["reply"] or "50000" in body["reply"]


def test_negative_eligibility_for_personal_loan_low_score(client):
    body = _post(
        client,
        "user_low_score",
        "Am I eligible for a personal loan? My income is 80000 and credit score is 600.",
    )
    assert "personal_loan" not in body["matched_products"]
    assert "700" in body["reply"]


# ----------------------------------------------------------------------
# 5. Product comparison
# ----------------------------------------------------------------------

def test_product_comparison_returns_only_catalogue_products(client):
    body = _post(
        client,
        "user_cmp",
        "Compare the travel card and the cashback card please.",
    )
    assert set(body["matched_products"]) >= {"travel_card", "cashback_card"}
    # Personal loan should not be invented into a card comparison answer.
    reply = body["reply"].lower()
    assert "travel" in reply
    assert "cashback" in reply


# ----------------------------------------------------------------------
# 6. Fee lookup
# ----------------------------------------------------------------------

def test_fee_lookup_grounded_in_catalogue(client):
    body = _post(client, "user_fee", "What is the annual fee on the travel credit card?")
    assert body["matched_products"] == ["travel_card"]
    # Must use the exact fee text from the catalogue.
    assert "2,999" in body["reply"]


# ----------------------------------------------------------------------
# 7. Out-of-scope rejection
# ----------------------------------------------------------------------

def test_out_of_scope_question_is_politely_declined(client):
    body = _post(client, "user_oos", "Should I invest in Bitcoin or stocks right now?")
    assert body["matched_products"] == []
    assert body["requires_more_info"] is False
    reply = body["reply"].lower()
    assert "travel" in reply and "cashback" in reply and "personal loan" in reply


# ----------------------------------------------------------------------
# 8. Per-user memory isolation
# ----------------------------------------------------------------------

def test_memory_is_isolated_per_user(client):
    # User A provides full profile.
    _post(client, "alice", "I am 30, income 80000, credit score 750")
    a = _post(client, "alice", "Am I eligible for the personal loan?")
    assert "personal_loan" in a["matched_products"]
    assert a["requires_more_info"] is False

    # User B is brand new — must NOT inherit Alice's profile.
    b = _post(client, "bob", "Am I eligible for the personal loan?")
    assert b["requires_more_info"] is True
    assert set(b["missing_fields"]) == {"monthly_income", "credit_score"}
    assert b["matched_products"] == []


# ----------------------------------------------------------------------
# Bonus sanity tests
# ----------------------------------------------------------------------

def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_reset_endpoint_clears_memory(client):
    _post(client, "carol", "I am 30, income 80000, credit score 750")
    r = client.post("/reset/carol")
    assert r.status_code == 200
    body = _post(client, "carol", "Am I eligible for the personal loan?")
    assert body["requires_more_info"] is True


def test_invalid_payload_is_rejected(client):
    r = client.post("/chat", json={"user_id": "", "message": "hi"})
    assert r.status_code in (400, 422)

    r = client.post("/chat", json={"user_id": "x", "message": ""})
    assert r.status_code in (400, 422)
