from pathlib import Path

import httpx
import pytest

from app.collectors.http import (
    CollectorPolicyError,
    OfficialSourceClient,
    RobotsDeniedError,
)


def test_robots_disallow_skips_official_endpoint_without_requesting_it() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        return httpx.Response(
            200,
            text="User-agent: *\nDisallow: /stats/\n",
            request=request,
        )

    with OfficialSourceClient(
        allowed_hosts={"ecb.europa.eu"},
        raw_directory=Path("unused"),
        transport=httpx.MockTransport(handler),
        sleep_fn=lambda _: None,
    ) as source:
        with pytest.raises(RobotsDeniedError):
            source.get_bytes(
                "https://www.ecb.europa.eu/stats/private.xml",
                raw_name="should-not-exist.xml",
            )

    assert requested == ["https://www.ecb.europa.eu/robots.txt"]


def test_blocked_job_sites_are_never_requested() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        return httpx.Response(200, request=request)

    with OfficialSourceClient(
        allowed_hosts={"linkedin.com"},
        raw_directory=Path("unused"),
        transport=httpx.MockTransport(handler),
        sleep_fn=lambda _: None,
    ) as source:
        with pytest.raises(CollectorPolicyError, match="Blocked source host"):
            source.get_bytes(
                "https://www.linkedin.com/pricing",
                raw_name="never-requested.html",
            )

    assert requested == []


def test_request_gap_and_robots_404_policy(tmp_path: Path) -> None:
    requested: list[str] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        return httpx.Response(200, content=b"official data", request=request)

    with OfficialSourceClient(
        allowed_hosts={"ecb.europa.eu"},
        raw_directory=tmp_path,
        transport=httpx.MockTransport(handler),
        sleep_fn=sleeps.append,
    ) as source:
        content, raw_file = source.get_bytes(
            "https://www.ecb.europa.eu/stats/data.xml",
            raw_name="official.xml",
        )

    assert content == b"official data"
    assert raw_file.read_bytes() == content
    assert requested == [
        "https://www.ecb.europa.eu/robots.txt",
        "https://www.ecb.europa.eu/stats/data.xml",
    ]
    assert sleeps and sleeps[0] >= 1.9, f"Expected >= 1.9s gap, got {sleeps[0]}"
