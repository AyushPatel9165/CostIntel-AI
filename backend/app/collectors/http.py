import time
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

USER_AGENT = "CostIntelAICollector/1.0 (+https://github.com/AyushPatel9165/CostIntel-AI)"
MIN_REQUEST_GAP_SECONDS = 2.0
MAX_ATTEMPTS = 2
BLOCKED_HOSTS = {
    "ambitionbox.com",
    "naukri.com",
    "glassdoor.com",
    "indeed.com",
    "linkedin.com",
    "clutch.co",
    "upwork.com",
    "fiverr.com",
    "goodfirms.co",
}


class CollectorPolicyError(RuntimeError):
    pass


class RobotsDeniedError(CollectorPolicyError):
    pass


class OfficialSourceClient:
    def __init__(
        self,
        *,
        allowed_hosts: set[str],
        raw_directory: Path,
        transport: httpx.BaseTransport | None = None,
        sleep_fn=time.sleep,
        monotonic_fn=time.monotonic,
        min_gap_seconds: float = MIN_REQUEST_GAP_SECONDS,
        user_agent: str = USER_AGENT,
    ) -> None:
        self.allowed_hosts = allowed_hosts
        self.raw_directory = raw_directory
        self.sleep_fn = sleep_fn
        self.monotonic_fn: Callable[[], float] = monotonic_fn
        self.min_gap_seconds = min_gap_seconds
        self.user_agent = user_agent
        self._last_request_at: dict[str, float] = {}
        self._robots: dict[str, tuple[RobotFileParser | None, float]] = {}
        self._raw_count = 0
        self._client = httpx.Client(
            timeout=60.0,
            follow_redirects=False,
            headers={"User-Agent": user_agent},
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "OfficialSourceClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _check_host(self, url: str) -> str:
        host = (urlparse(url).hostname or "").lower()
        if not host:
            raise CollectorPolicyError("Source URL has no hostname")
        if any(host == blocked or host.endswith(f".{blocked}") for blocked in BLOCKED_HOSTS):
            raise CollectorPolicyError(f"Blocked source host: {host}")
        if not any(host == allowed or host.endswith(f".{allowed}") for allowed in self.allowed_hosts):
            raise CollectorPolicyError(f"Source host is not allowlisted: {host}")
        return host

    def _wait_for_host(self, host: str, crawl_delay: float = 0.0) -> None:
        now = self.monotonic_fn()
        last = self._last_request_at.get(host)
        if last is not None:
            wait = max(self.min_gap_seconds, crawl_delay) - (now - last)
            if wait > 0:
                self.sleep_fn(wait)
        self._last_request_at[host] = self.monotonic_fn()

    def _check_robots(
        self,
        url: str,
        *,
        params: dict[str, str] | None = None,
    ) -> tuple[str, float]:
        host = self._check_host(url)
        robots_url = f"{urlparse(url).scheme}://{host}/robots.txt"
        robots_result = self._robots.get(host)
        if robots_result is None:
            self._wait_for_host(host)
            robots_response = self._client.get(robots_url)
            if robots_response.status_code == 404:
                # RFC 9309 treats a 4xx robots response as unavailable, not as a crawl prohibition.
                parser = None
                crawl_delay = 0.0
            elif robots_response.status_code == 200:
                parser = RobotFileParser(robots_url)
                parser.parse(robots_response.text.splitlines())
                crawl_delay = parser.crawl_delay(self.user_agent) or parser.crawl_delay("*") or 0.0
            else:
                raise CollectorPolicyError(
                    f"robots.txt could not be verified (HTTP {robots_response.status_code})"
                )
            self._robots[host] = (parser, crawl_delay)
            robots_result = (parser, crawl_delay)

        parser, crawl_delay = robots_result
        target_url = str(self._client.build_request("GET", url, params=params).url)
        if parser is not None and not parser.can_fetch(self.user_agent, target_url):
            raise RobotsDeniedError(f"robots.txt disallows {urlparse(url).path}")
        return host, crawl_delay

    def _request(self, url: str, *, params: dict[str, str] | None = None) -> httpx.Response:
        host, crawl_delay = self._check_robots(url, params=params)
        last_error: Exception | None = None
        for attempt in range(MAX_ATTEMPTS):
            self._wait_for_host(host, crawl_delay)
            try:
                response = self._client.get(url, params=params)
                if response.status_code == 429 or response.status_code >= 500:
                    response.raise_for_status()
                if response.is_redirect:
                    raise CollectorPolicyError("Redirected source URLs are not followed")
                response.raise_for_status()
                return response
            except httpx.HTTPStatusError as exc:
                last_error = exc
                if exc.response.status_code != 429 and exc.response.status_code < 500:
                    raise
            except httpx.TransportError as exc:
                last_error = exc
            if attempt + 1 < MAX_ATTEMPTS:
                self.sleep_fn(max(self.min_gap_seconds, crawl_delay))

        assert last_error is not None
        raise last_error

    def stream_to_file(
        self,
        url: str,
        *,
        raw_name: str,
        params: dict[str, str] | None = None,
    ) -> Path:
        """Stream a large official file directly to disk and preserve its raw bytes."""
        host, crawl_delay = self._check_robots(url, params=params)
        self.raw_directory.mkdir(parents=True, exist_ok=True)
        self._raw_count += 1
        path = self.raw_directory / f"{self._raw_count:04d}_{raw_name}"
        partial_path = path.with_suffix(path.suffix + ".partial")
        last_error: Exception | None = None
        for attempt in range(MAX_ATTEMPTS):
            self._wait_for_host(host, crawl_delay)
            try:
                with self._client.stream("GET", url, params=params) as response:
                    if response.is_redirect:
                        raise CollectorPolicyError("Redirected source URLs are not followed")
                    response.raise_for_status()
                    with partial_path.open("wb") as stream:
                        for chunk in response.iter_bytes():
                            stream.write(chunk)
                partial_path.replace(path)
                return path
            except httpx.HTTPStatusError as exc:
                last_error = exc
                partial_path.unlink(missing_ok=True)
                if exc.response.status_code != 429 and exc.response.status_code < 500:
                    raise
            except httpx.TransportError as exc:
                last_error = exc
                partial_path.unlink(missing_ok=True)
            if attempt + 1 < MAX_ATTEMPTS:
                self.sleep_fn(max(self.min_gap_seconds, crawl_delay))
        assert last_error is not None
        raise last_error

    def get_bytes(
        self,
        url: str,
        *,
        raw_name: str,
        params: dict[str, str] | None = None,
    ) -> tuple[bytes, Path]:
        response = self._request(url, params=params)
        self.raw_directory.mkdir(parents=True, exist_ok=True)
        self._raw_count += 1
        path = self.raw_directory / f"{self._raw_count:04d}_{raw_name}"
        path.write_bytes(response.content)
        return response.content, path
