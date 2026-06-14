from fastapi.testclient import TestClient


def test_missing_info_then_create_ticket(client: TestClient):
    first = client.post("/api/chat", json={"session_id": "sess-missing", "user_id": "u1", "message": "打印机坏了"})
    assert first.status_code == 200
    assert first.json()["next_action"] == "clarification"
    assert "contact" in first.json()["state"]["missing_fields"]

    second = client.post(
        "/api/chat",
        json={
            "session_id": "sess-missing",
            "user_id": "u1",
            "message": "3楼前台，编号 PRN-3F-01，我叫张三，电话 13800000000，急着用，一直无法打印",
        },
    )
    assert second.status_code == 200
    body = second.json()
    assert body["ticket"] is not None
    assert body["ticket"]["status"] == "created"


def test_self_service_success_does_not_create_ticket(client: TestClient):
    first = client.post(
        "/api/chat",
        json={
            "session_id": "sess-self-service",
            "user_id": "u1",
            "message": "会议室A投影仪没有画面，设备编号 PRJ-A-01，我叫李四，电话 13900000000，中等紧急",
        },
    )
    assert first.status_code == 200
    body = first.json()
    assert body["next_action"] == "self_service_follow_up"
    assert body["ticket"] is None
    assert body["state"]["self_service_steps"]

    second = client.post("/api/chat", json={"session_id": "sess-self-service", "user_id": "u1", "message": "好了，已经解决了"})
    assert second.status_code == 200
    assert second.json()["next_action"] == "closed"
    assert second.json()["ticket"] is None


def test_resolved_ticket_can_be_closed_or_reopened(client: TestClient):
    created = client.post(
        "/api/chat",
        json={
            "session_id": "sess-follow-up",
            "user_id": "u1",
            "message": "3楼扫码枪摔坏了，设备编号 SCN-WH-01，我叫王五，电话 13700000000，很急",
        },
    ).json()
    ticket_id = created["ticket"]["ticket_id"]
    client.patch(f"/mock-tickets/{ticket_id}", json={"status": "resolved", "event_note": "工程师已处理"})

    closed = client.post("/api/chat", json={"session_id": "sess-follow-up", "user_id": "u1", "message": "好了"})
    assert closed.status_code == 200
    assert closed.json()["ticket"]["status"] == "closed"

    created_again = client.post(
        "/api/chat",
        json={
            "session_id": "sess-reopen",
            "user_id": "u1",
            "message": "3楼门禁读卡器外壳破裂，设备编号 ACS-3F-01，我叫赵六，电话 13600000000，很急",
        },
    ).json()
    reopen_ticket_id = created_again["ticket"]["ticket_id"]
    client.patch(f"/mock-tickets/{reopen_ticket_id}", json={"status": "resolved", "event_note": "已更换读卡器"})
    reopened = client.post("/api/chat", json={"session_id": "sess-reopen", "user_id": "u1", "message": "还不行"})
    assert reopened.status_code == 200
    assert reopened.json()["ticket"]["status"] == "reopened"
