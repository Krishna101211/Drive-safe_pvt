"""docs/FIX_PLAN.md D1: five phones on one Wi-Fi (one IP) each get their own request limit."""


def test_five_phones_on_one_wifi_each_get_their_own_limit(make_client):
    c = make_client()
    body = {"text": "hello", "lang": "hi"}
    for i in range(5):  # 5 phones x 40 turns = 200 a minute from one IP: all fine (each phone is under its 60)
        for _ in range(40):
            assert c.post("/api/v1/turn", json=body, headers={"x-device-id": f"phone-{i}-abcdef"}).status_code == 200


def test_one_phone_over_its_limit_is_still_stopped(make_client):
    c = make_client()
    h = {"x-device-id": "phone-x-abcdef"}
    codes = [c.post("/api/v1/turn", json={"text": "hello", "lang": "hi"}, headers=h).status_code for _ in range(61)]
    assert codes[:60] == [200] * 60 and codes[60] == 429


def test_without_a_device_id_the_limit_is_per_ip_as_before(make_client):
    c = make_client()
    codes = [c.post("/api/v1/turn", json={"text": "hello", "lang": "hi"}).status_code for _ in range(61)]
    assert codes[60] == 429
