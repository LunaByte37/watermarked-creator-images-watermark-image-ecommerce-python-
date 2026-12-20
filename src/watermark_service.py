"""Small domain service for publishing watermarked creator images."""

import json
import os
import time
import base64
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    """An API envelope reported a business error."""


@dataclass(frozen=True)
class PublishRequest:
    creator_id: str
    filename: str
    image_base64: str
    watermark_text: str


@dataclass(frozen=True)
class PublishedImage:
    creator_id: str
    object_key: str
    download_url: str


def should_watermark(request: PublishRequest) -> bool:
    """Creator images are published only after a non-empty visible mark is chosen."""
    return bool(request.image_base64 and request.watermark_text.strip())


class InfraiClient:
    def __init__(self, api_key: str, opener: Any = urllib.request.urlopen) -> None:
        self.api_key = api_key
        self.opener = opener

    def _call(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            BASE_URL + path,
            data=payload,
            method=method,
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
            },
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                raw = response.read().decode("utf-8")
                envelope = json.loads(raw)
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"message": "request rejected"}
                    raise InfraiError(str(error))
                return envelope.get("data") or {}
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8")
                envelope = json.loads(raw)
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"message": "request rejected"}
                    if exc.code != 429:
                        raise InfraiError(str(error))
                if exc.code != 429 or attempt == 2:
                    raise
                retry_after = exc.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
        raise InfraiError("request did not complete")

    def publish(self, request: PublishRequest) -> PublishedImage:
        if not should_watermark(request):
            raise ValueError("an image and watermark text are required")
        bucket = "creator-images-" + request.creator_id
        self._call("POST", "/v1/storage/bucket/create", {"name": bucket})
        uploaded = self._call(
            "POST", "/v1/image/upload", {"file": request.image_base64, "filename": request.filename}
        )
        image = uploaded.get("image") or uploaded.get("image_id") or uploaded.get("url") or uploaded.get("id")
        if not image:
            raise InfraiError("upload returned no image reference")
        marked = self._call(
            "POST",
            "/v1/image/watermark",
            {
                "image": {"image_id": image} if uploaded.get("image_id") and image == uploaded["image_id"] else image,
                "text": request.watermark_text,
                "position": "bottom_right",
                "opacity": 0.7,
            },
        )
        object_key = request.creator_id + "/" + request.filename
        put = self._call(
            "POST",
            "/v1/storage/object/presign/" + bucket + "/" + object_key,
            {"op": "put", "expires_seconds": 900, "content_type": "image/jpeg"},
        )
        put_url = put.get("url")
        if not put_url:
            raise InfraiError("presign returned no PUT URL")
        marked_image = marked.get("image") or marked.get("url") or marked.get("data") or marked.get("base64")
        if not marked_image:
            raise InfraiError("watermark returned no image data")
        if isinstance(marked_image, str) and marked_image.startswith(("http://", "https://")):
            marked_image = self.opener(urllib.request.Request(marked_image)).read()
        elif isinstance(marked_image, str) and marked_image.startswith("data:"):
            marked_image = base64.b64decode(marked_image.split(",", 1)[1])
        elif isinstance(marked_image, str):
            marked_image = base64.b64decode(marked_image)
        put_request = urllib.request.Request(put_url, data=marked_image, method="PUT")
        put_request.add_header("Content-Type", "image/jpeg")
        self.opener(put_request)
        signed = self._call(
            "POST",
            "/v1/storage/object/presign/" + bucket + "/" + object_key,
            {"op": "get", "expires_seconds": 900, "response_disposition": "inline"},
        )
        return PublishedImage(request.creator_id, object_key, str(signed.get("url", marked.get("url", ""))))


def client_from_environment() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("set INFRAI_API_KEY before running the example")
    return InfraiClient(key)
