import os
import sys
from pathlib import Path

import boto3
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from moto import mock_aws

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lambda"))


@pytest.fixture(scope="session")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def aws(rsa_key, monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-2")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("BUCKET", "media-test-bucket")
    monkeypatch.setenv("CDN_DOMAIN", "d123.cloudfront.net")
    monkeypatch.setenv("KEY_PAIR_ID", "KTEST123")
    monkeypatch.setenv("SIGNING_KEY_PARAM", "/media/signing-key")
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket="media-test-bucket", CreateBucketConfiguration={"LocationConstraint": "eu-west-2"})
        pem = rsa_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
        boto3.client("ssm").put_parameter(Name="/media/signing-key", Value=pem, Type="SecureString")
        from app import handler
        handler._private_key.cache_clear()
        yield handler
