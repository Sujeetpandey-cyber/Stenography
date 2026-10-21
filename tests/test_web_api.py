"""Integration test for the Flask Web API."""

import io
import pytest
from server import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_web_index(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"StegoVault" in res.data


def test_web_sample_serve(client):
    res = client.get("/api/sample/carrier_sample.png")
    assert res.status_code == 200
    assert res.mimetype == "image/png"


def test_web_encode_and_decode_cycle(client):
    with open("samples/carrier_sample.png", "rb") as f:
        carrier_bytes = f.read()

    # 1. Inspect
    res_inspect = client.post(
        "/api/inspect",
        data={"image": (io.BytesIO(carrier_bytes), "carrier.png")},
        content_type="multipart/form-data",
    )
    assert res_inspect.status_code == 200
    inspect_json = res_inspect.get_json()
    assert inspect_json["success"] is True
    assert inspect_json["meta"]["width"] == 400

    # 2. Encode with password
    secret_msg = "Confidential web transmission: 100% verified!"
    password = "WebSecretPassword2026!"
    res_encode = client.post(
        "/api/encode",
        data={
            "image": (io.BytesIO(carrier_bytes), "carrier.png"),
            "message": secret_msg,
            "password": password,
            "format": "PNG",
        },
        content_type="multipart/form-data",
    )
    assert res_encode.status_code == 200
    enc_json = res_encode.get_json()
    assert enc_json["success"] is True
    assert "data_url" in enc_json

    # 3. Decode
    import base64
    stego_bytes = base64.b64decode(enc_json["data_url"].split(",")[1])

    res_decode = client.post(
        "/api/decode",
        data={
            "image": (io.BytesIO(stego_bytes), "stego.png"),
            "password": password,
        },
        content_type="multipart/form-data",
    )
    assert res_decode.status_code == 200
    dec_json = res_decode.get_json()
    assert dec_json["success"] is True
    assert dec_json["message"] == secret_msg

    # 4. Decode with wrong password fails
    res_wrong = client.post(
        "/api/decode",
        data={
            "image": (io.BytesIO(stego_bytes), "stego.png"),
            "password": "WrongPassword!",
        },
        content_type="multipart/form-data",
    )
    assert res_wrong.status_code == 400
    assert "Authentication failed" in res_wrong.get_json()["error"]
