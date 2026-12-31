"""CloudFront signed URLs (canned policy).

A signed URL lets someone download one private file for a short time without
the bucket ever being public. CloudFront checks the signature against the
public key it holds; only this API has the matching private key.
"""
from __future__ import annotations

import base64
import json
import time

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


def _cf_b64(data: bytes) -> str:
    # CloudFront's URL-safe variant of base64
    return base64.b64encode(data).decode().replace("+", "-").replace("=", "_").replace("/", "~")


def signed_url(url: str, key_pair_id: str, private_key_pem: str, expires_in: int = 900, now: int | None = None) -> str:
    expires = int(now if now is not None else time.time()) + expires_in
    policy = json.dumps(
        {"Statement": [{"Resource": url, "Condition": {"DateLessThan": {"AWS:EpochTime": expires}}}]},
        separators=(",", ":"),
    ).encode()
    key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    signature = key.sign(policy, padding.PKCS1v15(), hashes.SHA1())  # SHA-1 is what CloudFront requires
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}Expires={expires}&Signature={_cf_b64(signature)}&Key-Pair-Id={key_pair_id}"
