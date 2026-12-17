def test_safety_reply_keeps_business_evidence_and_original_handover_reason(demo):
    flow, _, client = demo

    def message(key, text):
        return client.post(
            "/webhooks/website",
            json={"event_id": key, "email": "desk@example.test", "message": text},
        )

    message("a", "I own the firm. Need a mobile app this month. USD 9000.")
    flow.drain()
    message("b", "I want a human to handle a complaint.")
    message("c", "Here are my notes.")
    record = client.get("/api/leads/1").json()
    assert record["status"] == "HANDED_OVER"
    assert (
        len(record["handovers"]) == 1
        and record["handovers"][0]["reason"] == "safety_review"
    )
    score = record["scores"][-1]
    assert score["version"] == 3 and score["decision"]["tier"] == "Hot"
    assert (
        score["decision"]["recommended_action"] == "review"
        and score["decision"]["carried_from_version"] == 1
    )
