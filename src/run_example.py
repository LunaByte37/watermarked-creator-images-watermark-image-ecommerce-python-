import argparse

from watermark_service import PublishRequest, client_from_environment


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish one watermarked creator image")
    parser.add_argument("--creator", required=True)
    parser.add_argument("--filename", required=True)
    parser.add_argument("--image-base64", required=True)
    parser.add_argument("--watermark", required=True)
    args = parser.parse_args()
    result = client_from_environment().publish(
        PublishRequest(args.creator, args.filename, args.image_base64, args.watermark)
    )
    print(f"published {result.object_key}: {result.download_url}")


if __name__ == "__main__":
    main()
