def test_notification_health_is_forwarded(client, calls):
    response = client.get("/api/notifications/health")

    assert response.status_code == 200
    assert str(calls[0].url) == "http://notification:8004/health"
