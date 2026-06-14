from app.graph.routing import route_after_follow_up, route_after_intake, route_after_ticket, route_after_troubleshooting


def test_route_after_intake_requires_clarification_for_missing_fields():
    assert route_after_intake({"intent": "device_incident", "missing_fields": ["contact"]}) == "clarification"


def test_route_after_intake_sends_complete_incident_to_troubleshooting():
    assert route_after_intake({"intent": "device_incident", "missing_fields": []}) == "troubleshooting"


def test_route_after_troubleshooting_creates_ticket_when_needed():
    assert route_after_troubleshooting({"need_ticket": True}) == "ticket"


def test_route_after_ticket_always_follows_up():
    assert route_after_ticket({}) == "follow_up"


def test_route_after_follow_up_ends_when_closed():
    assert route_after_follow_up({"closure_confirmed": True}) == "end"
