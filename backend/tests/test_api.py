"""End-to-end API tests (FastAPI TestClient). Mirrors the hackathon acceptance tests."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_config_without_any_keys_does_not_crash(client):
    r = client.get("/config")
    assert r.status_code == 200
    body = r.json()
    assert body["ai_replies"] is False and body["whatsapp_number"] is None and body["simulated"] is True


def test_reading_save_and_fetch(client):
    r = client.post("/readings", json={"type": "bp", "value": 150, "value2": 95})
    assert r.status_code == 200
    client.post("/readings", json={"type": "sugar", "value": 140})
    rows = client.get("/readings?days=7").json()
    assert [(x["type"], x["value"], x["value2"]) for x in rows] == [("bp", 150, 95), ("sugar", 140, None)]
    summary = client.get("/caregiver/summary").json()
    assert summary["latest_bp"]["value"] == 150 and summary["latest_sugar"]["value"] == 140


def test_invalid_readings_are_rejected(client):
    assert client.post("/readings", json={"type": "bp", "value": 95, "value2": 150}).status_code == 422
    assert client.post("/readings", json={"type": "bp", "value": 150}).status_code == 422
    assert client.post("/readings", json={"type": "sugar", "value": 5}).status_code == 422


def test_medicine_take_is_logged(client):
    meds = client.get("/medicines").json()
    assert len(meds) == 3 and all(m["status"] == "pending" for m in meds)
    r = client.post("/medicine/take", json={"medicine_id": meds[0]["id"]})
    assert r.json()["taken_ids"] == [meds[0]["id"]]
    after = client.get("/medicines").json()
    assert [m["status"] for m in after] == ["taken", "pending", "pending"]
    again = client.post("/medicine/take", json={"medicine_id": meds[0]["id"]})
    assert again.json()["taken_ids"] == []  # already taken: no duplicate log


def test_marathi_voice_marks_medicine_taken_with_marathi_reply(client):
    r = client.post("/voice/intent", json={"text": "mi goli ghetli", "language": "mr"})
    body = r.json()
    assert body["intent"] == "take_medicine"
    assert "सेव्ह झाले" in body["caption"]
    assert any(m["status"] == "taken" for m in client.get("/medicines").json())


def test_voice_bp_is_saved_and_visible_to_caregiver(client):
    body = client.post("/voice/intent", json={"text": "BP 150 by 95", "language": "en"}).json()
    assert body["intent"] == "log_bp" and "150/95" in body["caption"]
    assert client.get("/caregiver/summary").json()["latest_bp"]["value2"] == 95


def test_voice_emergency_starts_once_and_second_trigger_is_deduped(client):
    first = client.post("/voice/intent", json={"text": "seene mein dard", "language": "hing"}).json()
    assert first["intent"] == "emergency" and first["emergency_created"] is True
    second = client.post("/emergency/start", json={"source": "button"}).json()
    assert second["duplicate"] is True and second["emergency"]["id"] == first["emergency"]["id"]
    third = client.post("/voice/intent", json={"text": "bachao", "language": "hi"}).json()
    assert third["emergency_created"] is False
    current = client.get("/emergency/current").json()["emergency"]
    assert len(current["alerts"]) == 1 and current["alerts"][0]["simulated"] is True
    assert current["trigger_count"] == 3


def test_emergency_flow_ack_and_resolve(client):
    client.post("/onboarding", json={"language": "hi", "name": "Asha", "contacts": [{"name": "Ravi", "phone": "9000000001"}]})
    started = client.post("/emergency/start", json={}).json()["emergency"]
    summary = client.get("/caregiver/summary").json()
    assert summary["emergency"]["id"] == started["id"]
    acked = client.post("/emergency/ack", json={"by": "caregiver"}).json()
    assert acked["emergency"]["caregiver_acked"] is True
    done = client.post("/emergency/resolve", json={"by": "caregiver"}).json()
    assert done["emergency"]["status"] == "resolved"
    summary = client.get("/caregiver/summary").json()
    assert summary["emergency"] is None and summary["last_resolved"]["resolved_by"] == "caregiver"


def test_pairing_code(client):
    code = client.get("/me").json()["pairing_code"]
    assert client.post("/pair", json={"code": code}).json()["ok"] is True
    assert client.post("/pair", json={"code": "nope"}).status_code == 403


def test_websocket_receives_live_emergency(client):
    with client.websocket_connect("/caregiver/live") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post("/emergency/start", json={})
        assert ws.receive_json()["type"] == "emergency_started"
