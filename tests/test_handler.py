import json

import boto3
import pytest


def call(handler, route, body=None, path=None):
    event = {"routeKey": route, "body": json.dumps(body) if body is not None else None, "pathParameters": path}
    r = handler.lambda_handler(event, None)
    return r["statusCode"], json.loads(r["body"])


def test_upload_returns_presigned_url(aws):
    status, body = call(aws, "POST /uploads", {"filename": "Holiday photo.JPG", "contentType": "image/jpeg", "size": 2048})
    assert status == 201
    assert body["key"].startswith("media/") and body["key"].endswith("Holiday_photo.JPG")
    assert "X-Amz-Signature" in body["uploadUrl"] and body["expiresIn"] == 300


@pytest.mark.parametrize("payload, message", [
    ({"filename": "x.exe", "contentType": "application/x-msdownload", "size": 10}, "not allowed"),
    ({"filename": "big.mp4", "contentType": "video/mp4", "size": 200 * 1024 * 1024}, "100 MB"),
    ({"filename": "empty.png", "contentType": "image/png", "size": 0}, "100 MB"),
])
def test_upload_rejects_bad_files(aws, payload, message):
    status, body = call(aws, "POST /uploads", payload)
    assert status == 400 and message in body["error"]


def test_list_returns_signed_cdn_urls(aws):
    boto3.client("s3").put_object(Bucket="media-test-bucket", Key="media/abc-cat.png", Body=b"x")
    status, body = call(aws, "GET /media")
    assert status == 200 and len(body["items"]) == 1
    item = body["items"][0]
    assert item["id"] == "abc-cat.png"
    assert item["url"].startswith("https://d123.cloudfront.net/media/abc-cat.png?Expires=")
    assert "Key-Pair-Id=KTEST123" in item["url"]


def test_delete_and_path_traversal(aws):
    s3 = boto3.client("s3")
    s3.put_object(Bucket="media-test-bucket", Key="media/abc-cat.png", Body=b"x")
    assert call(aws, "DELETE /media/{id}", path={"id": "abc-cat.png"})[0] == 204
    assert s3.list_objects_v2(Bucket="media-test-bucket").get("KeyCount") == 0
    assert call(aws, "DELETE /media/{id}", path={"id": "../secret"})[0] == 400


def test_unknown_route_and_bad_body(aws):
    assert call(aws, "GET /nope")[0] == 404
    r = aws.lambda_handler({"routeKey": "POST /uploads", "body": "{not json"}, None)
    assert r["statusCode"] == 400


def test_safe_name():
    from app.handler import safe_name
    assert safe_name("../../etc/passwd") == "passwd"
    assert safe_name("my file (1).png") == "my_file__1_.png"
    assert safe_name("...") == "file"
