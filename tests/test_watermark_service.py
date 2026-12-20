from src.watermark_service import PublishRequest, should_watermark


def test_publishing_requires_a_visible_watermark() -> None:
    request = PublishRequest("creator-7", "portrait.jpg", "encoded-image", "  Studio 7  ")
    assert should_watermark(request) is True
    assert should_watermark(PublishRequest("creator-7", "portrait.jpg", "encoded-image", "  ")) is False
