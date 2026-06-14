from fastapi.testclient import TestClient


def test_mock_ticket_lifecycle(client: TestClient):
    create_response = client.post(
        "/mock-tickets",
        json={
            "reporter_name": "张三",
            "contact": "13800000000",
            "device_type": "printer",
            "device_id": "PRN-3F-01",
            "location": "3楼前台",
            "issue_description": "打印机卡纸",
            "priority": "high",
        },
    )
    assert create_response.status_code == 200
    created = create_response.json()
    assert created["status"] == "created"
    assert created["assigned_team"] == "office_device_support"

    ticket_id = created["ticket_id"]
    get_response = client.get(f"/mock-tickets/{ticket_id}")
    assert get_response.status_code == 200
    assert get_response.json()["ticket_id"] == ticket_id

    patch_response = client.patch(f"/mock-tickets/{ticket_id}", json={"status": "resolved", "event_note": "已清理卡纸"})
    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "resolved"
