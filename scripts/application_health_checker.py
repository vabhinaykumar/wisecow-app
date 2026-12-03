#!/usr/bin/env python3
"""Check whether an HTTP(S) endpoint returns the expected status code."""

import argparse
import sys
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def positive_float(value: str) -> float:
    number = float(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def check_url(url: str, timeout: float, expected_status: int) -> tuple[bool, Optional[int], Optional[str]]:
    request = Request(url, method="GET", headers={"User-Agent": "wisecow-health-check/1.0"})
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
    except HTTPError as error:
        status = error.code
        error.close()
    except (URLError, TimeoutError, ValueError) as error:
        return False, None, str(error)

    return status == expected_status, status, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="HTTP or HTTPS URL to check")
    parser.add_argument("--timeout", type=positive_float, default=5.0)
    parser.add_argument("--expected-status", type=int, default=200)
    args = parser.parse_args()

    parsed_url = urlparse(args.url)
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        parser.error("url must be an absolute HTTP or HTTPS URL")

    is_up, status, error = check_url(args.url, args.timeout, args.expected_status)
    if error is not None:
        print(f"DOWN: request failed: {error}", file=sys.stderr)
        return 1
    if is_up:
        print(f"UP: HTTP {status} from {args.url}")
        return 0

    print(
        f"DOWN: expected HTTP {args.expected_status}, received HTTP {status} from {args.url}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
