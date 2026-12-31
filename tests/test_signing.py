import base64
import json
from urllib.parse import parse_qs, urlparse

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from app.signing import signed_url


def _pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


def test_signed_url_verifies_with_public_key(rsa_key):
    url = "https://d123.cloudfront.net/media/a.png"
    signed = signed_url(url, "KTEST", _pem(rsa_key), expires_in=600, now=1_800_000_000)
    q = parse_qs(urlparse(signed).query)
    assert q["Expires"] == ["1800000600"] and q["Key-Pair-Id"] == ["KTEST"]
    sig = base64.b64decode(q["Signature"][0].replace("-", "+").replace("_", "=").replace("~", "/"))
    policy = json.dumps({"Statement": [{"Resource": url, "Condition": {"DateLessThan": {"AWS:EpochTime": 1800000600}}}]}, separators=(",", ":")).encode()
    rsa_key.public_key().verify(sig, policy, padding.PKCS1v15(), hashes.SHA1())  # raises if invalid


def test_signed_url_uses_url_safe_characters(rsa_key):
    signed = signed_url("https://d123.cloudfront.net/x", "K", _pem(rsa_key))
    sig = parse_qs(urlparse(signed).query)["Signature"][0]
    assert not set("+/=") & set(sig)
