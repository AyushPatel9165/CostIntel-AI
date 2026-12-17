from pathlib import Path

import httpx
import pytest

from app.collectors.http import (
    CollectorPolicyError,
    MIN_REQUEST_GAP_SECONDS,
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
    request_times: list[float] = []
    clock = [0.0]

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        request_times.append(clock[0])
        if request.url.path == "/robots.txt":
            clock[0] += 0.2
            return httpx.Response(404, request=request)
        return httpx.Response(200, content=b"official data", request=request)

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock[0] += seconds

    with OfficialSourceClient(
        allowed_hosts={"ecb.europa.eu"},
        raw_directory=tmp_path,
        transport=httpx.MockTransport(handler),
        sleep_fn=sleep,
        monotonic_fn=lambda: clock[0],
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
    assert sleeps
    assert request_times[1] - request_times[0] >= MIN_REQUEST_GAP_SECONDS
