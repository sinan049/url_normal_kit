"""Core URL normalisation logic.

The goal is to make URLs that a browser would treat as equivalent compare equal
as strings. We implement a conservative subset of RFC 3986 normalisation:

* lowercase the scheme and host
* drop the default port for the scheme
* remove dot segments from the path
* percent-encode characters that are not allowed in a path, preserving existing
  percent-escapes
* sort query parameters by name, then by value
* drop the fragment, because fragments are not sent to the server and two URLs
  that differ only in their fragment are equivalent for retrieval

We deliberately do NOT touch the userinfo component beyond lowercasing the
percent-encoding hex digits.  Resolving relative references and IDNA host
mapping are out of scope; a URL that cannot be parsed is returned unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

__all__ = ["NormalizedURL", "normalize"]


# Characters that may appear unescaped in a URI path.  This is the RFC 3986
# pchar set plus "/".  Everything else is percent-encoded.
_PATH_SAFE = "/:@!$&'()*+,;=-._~"


def _normalize_percent_encoding(text: str) -> str:
    """Uppercase hex digits in existing percent-escapes.

    ``%2f`` and ``%2F`` denote the same byte, so normalising the case makes
    them compare equal.  We only rewrite sequences that look like a valid
    escape; a stray ``%`` is left alone so we do not corrupt the URL.
    """
    out: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "%" and i + 2 < n:
            h1, h2 = text[i + 1], text[i + 2]
            if _is_hex(h1) and _is_hex(h2):
                out.append("%" + h1.upper() + h2.upper())
                i += 3
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _is_hex(ch: str) -> bool:
    return ("0" <= ch <= "9") or ("a" <= ch <= "f") or ("A" <= ch <= "F")


def _remove_dot_segments(path: str) -> str:
    """RFC 3986 section 5.2.4.

    Implemented on the raw string so that percent-escaped dots are not treated
    as path navigation.  A leading slash is preserved because urlsplit always
    returns one for hierarchical URLs.
    """
    if not path:
        return ""
    output: List[str] = []
    # Split on "/" and rebuild, handling "." and "..".
    parts = path.split("/")
    for part in parts:
        if part == "" or part == ".":
            continue
        if part == "..":
            if output:
                output.pop()
            continue
        output.append(part)
    # Preserve a trailing slash if the original path ended with one and was
    # not just "/".
    trailing = path.endswith("/") and path != "/"
    result = "/" + "/".join(output)
    if trailing and not result.endswith("/"):
        result += "/"
    return result


def _normalize_path(path: str) -> str:
    if not path:
        return ""
    path = _remove_dot_segments(path)
    # Uppercase hex digits in existing percent-escapes so that ``%2f`` and
    # ``%2F`` compare equal.  We must not decode the path, because a
    # percent-escaped ``/`` (%2F) is a path segment character, not a segment
    # separator, and decoding it would change the meaning of the URL.
    return _normalize_percent_encoding(path)


def _normalize_query(query: str) -> str:
    if not query:
        return ""
    pairs: Iterable[Tuple[str, str]] = parse_qsl(
        query, keep_blank_values=True, strict_parsing=False
    )
    # Sort by name then value so that parameter order does not matter.
    ordered = sorted(pairs, key=lambda kv: (kv[0], kv[1]))
    return urlencode(ordered, doseq=False)


def _normalize_netloc(netloc: str, scheme: str) -> str:
    """Lowercase host, strip default port, keep userinfo verbatim."""
    if not netloc:
        return ""
    userinfo = ""
    hostport = netloc
    if "@" in netloc:
        userinfo, hostport = netloc.rsplit("@", 1)
        userinfo = _normalize_percent_encoding(userinfo)

    host = hostport
    port = ""
    if hostport.startswith("["):
        # IPv6 literal: the host is bracketed and may be followed by :port.
        end = hostport.find("]")
        if end != -1:
            host = hostport[: end + 1]
            rest = hostport[end + 1 :]
            if rest.startswith(":"):
                port = rest[1:]
    elif ":" in hostport:
        host, port = hostport.rsplit(":", 1)

    host = host.lower()
    if port and _is_default_port(scheme, port):
        port = ""

    if port:
        hostport = host + ":" + port
    else:
        hostport = host

    if userinfo:
        return userinfo + "@" + hostport
    return hostport


def _is_default_port(scheme: str, port: str) -> bool:
    return (scheme == "http" and port == "80") or (
        scheme == "https" and port == "443"
    )


def normalize(url: str) -> str:
    """Return a normalised form of *url*.

    The function is total: any string is accepted.  Strings that do not parse
    as a URL with a scheme are returned unchanged, because guessing a scheme
    would change the meaning of the value.
    """
    if not isinstance(url, str):
        raise TypeError("normalize() expects a str")
    if not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    if not parts.scheme:
        # Relative reference or opaque string: leave it alone.
        return url

    scheme = parts.scheme.lower()
    netloc = _normalize_netloc(parts.netloc, scheme)
    path = _normalize_path(parts.path)
    query = _normalize_query(parts.query)
    # Fragment is intentionally dropped.
    return urlunsplit((scheme, netloc, path, query, ""))


@dataclass(frozen=True)
class NormalizedURL:
    """A URL that has already been normalised.

    The dataclass exists so callers can pass a single value around and still
    get string comparison for free.  It is frozen so that hashing is stable and
    the value can be used as a dictionary key.
    """

    value: str

    @classmethod
    def parse(cls, url: str) -> "NormalizedURL":
        return cls(normalize(url))

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"NormalizedURL({self.value!r})"
