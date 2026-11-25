# url_normal_kit

Normalise URLs so that equivalent ones compare equal as strings.

```python
from url_normal_kit import normalize, NormalizedURL

normalize("HTTP://Example.COM:80/a/./b/../c?b=2&a=1#frag")
# 'http://example.com/a/c?a=1&b=2'

NormalizedURL.parse("HTTP://EXAMPLE.COM:80/a") == NormalizedURL.parse("http://example.com/a")
# True
```

## Why this exists

Two URLs that a browser resolves to the same resource often differ in casing,
default ports, dot segments, query order, and fragment.  Comparing them as raw
strings is therefore unreliable.  This library applies a conservative subset of
RFC 3986 normalisation so that the common equivalences collapse to one form.

The trade-off is deliberate: we do not resolve relative references, do not
perform IDNA host mapping, and drop the fragment unconditionally.  Dropping the
fragment is safe for retrieval because fragments are never sent to a server,
but it does mean two URLs that differ only by a fragment compare equal.  If you
need to distinguish fragments, keep the original string alongside the
normalised one.

## What it does

* lowercases the scheme and host
* removes the default port for `http` (80) and `https` (443)
* removes `.` and `..` path segments per RFC 3986 section 5.2.4
* uppercases hex digits in percent-escapes
* sorts query parameters by name, then value
* drops the fragment

## Awkward edge

A URL without a scheme (for example `../relative/path`) is returned unchanged.
Guessing a scheme would change the meaning of the value, and there is no base
URL to resolve against.  Similarly, a string that fails to parse is returned
verbatim rather than raising.

## API

* `normalize(url: str) -> str` — returns the normalised string.  Raises
  `TypeError` if `url` is not a `str`.
* `NormalizedURL(value: str)` — frozen dataclass wrapping an already-normalised
  string.  `NormalizedURL.parse(url)` normalises first.  Instances compare by
  value and are hashable.
