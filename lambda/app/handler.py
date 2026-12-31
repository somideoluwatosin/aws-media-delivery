"""API for the media platform, behind API Gateway (HTTP API) with a Cognito JWT authorizer.

Routes:
  POST /uploads        -> short-lived presigned S3 URL to upload one file
  GET  /media          -> list files, each with a short-lived CloudFront signed URL
  DELETE /media/{id}   -> delete a file
"""
from __future__ import annotations

import json
import os
import re
import uuid
from functools import lru_cache

import boto3

from app.signing import signed_url

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "video/mp4", "application/pdf"}
MAX_BYTES = 100 * 1024 * 1024
PREFIX = "media/"


def _cfg(name: str) -> str:
    return os.environ[name]


@lru_cache(maxsize=1)
def _private_key() -> str:
    ssm = boto3.client("ssm")
    return ssm.get_parameter(Name=_cfg("SIGNING_KEY_PARAM"), WithDecryption=True)["Parameter"]["Value"]


def _resp(status: int, body) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def safe_name(name: str) -> str:
    """Keep a readable, safe file name: letters, digits, dot, dash, underscore."""
    base = name.replace("\\", "/").split("/")[-1]
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return base[:100] or "file"


def create_upload(body: dict) -> dict:
    content_type = body.get("contentType", "")
    size = int(body.get("size", 0))
    if content_type not in ALLOWED_TYPES:
        return _resp(400, {"error": f"File type not allowed: {content_type or 'missing'}"})
    if not 0 < size <= MAX_BYTES:
        return _resp(400, {"error": "File must be between 1 byte and 100 MB"})
    key = f"{PREFIX}{uuid.uuid4().hex}-{safe_name(body.get('filename', 'file'))}"
    url = boto3.client("s3").generate_presigned_url(
        "put_object",
        Params={"Bucket": _cfg("BUCKET"), "Key": key, "ContentType": content_type},
        ExpiresIn=300,
    )
    return _resp(201, {"key": key, "uploadUrl": url, "expiresIn": 300})


def list_media() -> dict:
    s3 = boto3.client("s3")
    items = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=_cfg("BUCKET"), Prefix=PREFIX):
        for obj in page.get("Contents", []):
            url = f"https://{_cfg('CDN_DOMAIN')}/{obj['Key']}"
            items.append({
                "id": obj["Key"][len(PREFIX):],
                "size": obj["Size"],
                "uploadedAt": obj["LastModified"].isoformat(),
                "url": signed_url(url, _cfg("KEY_PAIR_ID"), _private_key()),
            })
    items.sort(key=lambda i: i["uploadedAt"], reverse=True)
    return _resp(200, {"items": items})


def delete_media(media_id: str) -> dict:
    if not media_id or "/" in media_id or ".." in media_id:
        return _resp(400, {"error": "Invalid id"})
    boto3.client("s3").delete_object(Bucket=_cfg("BUCKET"), Key=PREFIX + media_id)
    return _resp(204, {})


def lambda_handler(event, context):
    route = event.get("routeKey", "")
    try:
        if route == "POST /uploads":
            return create_upload(json.loads(event.get("body") or "{}"))
        if route == "GET /media":
            return list_media()
        if route == "DELETE /media/{id}":
            return delete_media((event.get("pathParameters") or {}).get("id", ""))
        return _resp(404, {"error": "Not found"})
    except (ValueError, json.JSONDecodeError):
        return _resp(400, {"error": "Invalid request body"})
