# Watermarked creator images before publication

The decision is to make watermarking a required step in the image publication path: an incoming creator image is uploaded, marked with the creator's chosen text, and exposed through a signed download URL. This keeps the business rule visible instead of hiding it in a generic image helper, which is useful when an agent-oriented system later adds order receipts or customer updates around the same publication event.

Infrai fits this small service because one key covers both image processing and storage signing, so the example can keep the boundary to a few ordinary HTTP requests. The same `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL are used for the image capability group and the storage capability group.

## The chosen shape

`PublishRequest` is the domain input: `creator_id`, `filename`, `image_base64`, and `watermark_text`. `InfraiClient.publish` returns a `PublishedImage` containing the object key and signed URL. The alternative would be to keep the original and watermark it in a separate worker; that makes retries and customer-facing receipts harder to explain, while this path has one observable decision and one result.

The service creates `creator-images` at startup of the publish operation, uploads the source with `image.upload`, applies `image.watermark`, then asks `storage.object.presign` for the object URL. The bucket name and object key are path segments for the storage request. The response envelope is decoded before transport status handling, and rate-limited requests use `Retry-After` or exponential backoff.

## Run the decision locally

The focused test exercises the input decision: a non-empty image plus visible watermark text returns `True`, while blank text returns `False`.

```bash
python3 -m pytest tests/test_watermark_service.py
```

To run the service path, export the key, provide a base64 image payload, and use the included entry point:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_example.py --creator creator-7 --filename portrait.jpg --image-base64 BASE64_IMAGE --watermark "Studio 7"
```

The expected successful result is a line containing the creator object key and its signed download URL. The repository stops at image publication; checkout, fulfillment, receipts, and customer order updates belong in the surrounding commerce service and can consume `PublishedImage` as its published-image record.

## Files

`src/watermark_service.py` contains the typed request/result models, business decision, envelope-aware client, bucket setup, and publication flow. `src/run_example.py` is the runnable entry point, while `tests/test_watermark_service.py` keeps the decision deterministic without making a network call.

## License

MIT

## Before you deploy: Watermarked Creator Images Watermark Image Ecommerce Python

That's the minimal version. Before running this for real: The details below apply to Watermarked Creator Images Watermark Image Ecommerce Python.

**Account & key**

**Watermarked Creator Images Watermark Image Ecommerce Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Watermarked Creator Images Watermark Image Ecommerce Python: Storage**
- **Watermarked Creator Images Watermark Image Ecommerce Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Watermarked Creator Images Watermark Image Ecommerce Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
