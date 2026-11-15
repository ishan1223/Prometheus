"""
Read-only URL fetch tool with SSRF protections.
"""
import ipaddress
import socket
from urllib.parse import urlparse

import httpx

from app.services.tools.base import Tool, ToolResult

MAX_RESPONSE_CHARS = 8_000
FETCH_TIMEOUT_SECONDS = 8.0


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, "Only http/https URLs are allowed."
    if not parsed.hostname:
        return False, "URL has no hostname."

    try:
        resolved = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        return False, f"Could not resolve hostname: {parsed.hostname}"

    for family, _, _, _, sockaddr in resolved:
        ip = ipaddress.ip_address(sockaddr[0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            return False, f"Refusing to fetch a non-public address ({ip})."

    return True, ""


class WebFetchTool(Tool):
    name = "web_fetch"
    description = (
        "Fetch the text content of a public URL to inform your work — e.g. "
        "researching a topic, checking current documentation, or citing a source. "
        "Read-only; cannot submit forms or interact with the page."
    )

    async def run(self, url: str) -> ToolResult:
        is_safe, reason = _is_safe_public_url(url)
        if not is_safe:
            return ToolResult(success=False, output="", error=reason)

        try:
            async with httpx.AsyncClient(follow_redirects=False, timeout=FETCH_TIMEOUT_SECONDS) as client:
                response = await client.get(url, headers={"User-Agent": "Prometheus-Agent/1.0"})
        except httpx.HTTPError as exc:
            return ToolResult(success=False, output="", error=f"Fetch failed: {exc}")

        if response.status_code >= 400:
            return ToolResult(success=False, output="", error=f"HTTP {response.status_code}")
        if response.is_redirect:
            return ToolResult(success=False, output="", error="Redirects are not followed for safety.")

        text = response.text[:MAX_RESPONSE_CHARS]
        return ToolResult(success=True, output=text)
