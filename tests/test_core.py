import unittest

from url_normal_kit import NormalizedURL, normalize


class NormalizeTests(unittest.TestCase):
    def test_lowercases_scheme_and_host(self):
        self.assertEqual(normalize("HTTP://Example.COM/Path"), "http://example.com/Path")

    def test_drops_default_port(self):
        self.assertEqual(normalize("http://example.com:80/a"), "http://example.com/a")
        self.assertEqual(normalize("https://example.com:443/a"), "https://example.com/a")

    def test_keeps_non_default_port(self):
        self.assertEqual(normalize("http://example.com:8080/a"), "http://example.com:8080/a")

    def test_removes_dot_segments(self):
        self.assertEqual(normalize("http://example.com/a/./b/../c"), "http://example.com/a/c")

    def test_preserves_trailing_slash(self):
        self.assertEqual(normalize("http://example.com/a/b/"), "http://example.com/a/b/")

    def test_sorts_query_parameters(self):
        self.assertEqual(
            normalize("http://example.com/?b=2&a=1"),
            "http://example.com/?a=1&b=2",
        )

    def test_blank_query_value_is_kept(self):
        self.assertEqual(
            normalize("http://example.com/?b=&a=1"),
            "http://example.com/?a=1&b=",
        )

    def test_drops_fragment(self):
        self.assertEqual(normalize("http://example.com/a#section"), "http://example.com/a")

    def test_uppercases_percent_escapes(self):
        self.assertEqual(
            normalize("http://example.com/a%2fb"),
            "http://example.com/a%2Fb",
        )

    def test_relative_reference_is_returned_unchanged(self):
        self.assertEqual(normalize("../relative/path"), "../relative/path")

    def test_empty_string(self):
        self.assertEqual(normalize(""), "")

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            normalize(None)  # type: ignore[arg-type]

    def test_ipv6_host_is_lowercased(self):
        self.assertEqual(
            normalize("http://[2001:DB8::1]:80/a"),
            "http://[2001:db8::1]/a",
        )

    def test_userinfo_is_preserved(self):
        self.assertEqual(
            normalize("http://User:Pass@Example.com/a"),
            "http://User:Pass@example.com/a",
        )


class NormalizedURLTests(unittest.TestCase):
    def test_parse_normalizes(self):
        value = NormalizedURL.parse("HTTP://Example.com:80/a")
        self.assertEqual(value.value, "http://example.com/a")

    def test_equality_after_normalisation(self):
        a = NormalizedURL.parse("http://example.com/a")
        b = NormalizedURL.parse("HTTP://EXAMPLE.COM:80/a")
        self.assertEqual(a, b)

    def test_hashable(self):
        a = NormalizedURL.parse("http://example.com/a")
        b = NormalizedURL.parse("HTTP://EXAMPLE.COM:80/a")
        self.assertEqual(hash(a), hash(b))

    def test_str_and_repr(self):
        value = NormalizedURL("http://example.com/a")
        self.assertEqual(str(value), "http://example.com/a")
        self.assertEqual(repr(value), "NormalizedURL('http://example.com/a')")


if __name__ == "__main__":
    unittest.main()
