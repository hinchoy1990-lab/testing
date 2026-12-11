"""Public URL, forwarded client address, and the 4-character PIN floor."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from party_store import clean_pin
from server import client_key, player_link


class PublicUrlTests(unittest.TestCase):
    def test_pin_floor_stays_at_four_characters(self):
        self.assertEqual(clean_pin("2468"), "2468")
        self.assertIsNone(clean_pin("123"))
        self.assertEqual(clean_pin("  ab12  "), "ab12")

    def test_localhost_still_uses_the_lan_address(self):
        link = player_link("127.0.0.1:8080", None, None, 8080, ["http://192.168.1.20:8080/"])
        self.assertEqual(link["playerUrl"], "http://192.168.1.20:8080/")
        self.assertTrue(link["openedOnLocalhost"])

    def test_public_host_with_https_is_not_a_lan_address(self):
        link = player_link("party.example.com", "https", None, 10000, ["http://10.0.0.5:10000/"])
        self.assertEqual(link["playerUrl"], "https://party.example.com/")
        self.assertFalse(link["openedOnLocalhost"])
        self.assertNotIn("10.0.0.5", link["playerUrl"])
        self.assertNotIn("192.168", link["playerUrl"])

    def test_forwarded_host_wins_over_an_internal_address(self):
        link = player_link(
            "10.0.0.8:10000",
            "https,http",
            "party.example.com",
            10000,
            ["http://172.16.0.4:10000/"],
        )
        self.assertEqual(link["playerUrl"], "https://party.example.com/")

    def test_opening_by_lan_ip_keeps_that_address(self):
        link = player_link("192.168.1.20:8080", None, None, 8080, ["http://10.0.0.9:8080/"])
        self.assertEqual(link["playerUrl"], "http://192.168.1.20:8080/")
        self.assertFalse(link["openedOnLocalhost"])

    def test_client_key_uses_the_forwarded_address(self):
        self.assertEqual(client_key("203.0.113.5, 10.0.0.1", "10.0.0.1"), "203.0.113.5")
        self.assertEqual(client_key(None, "127.0.0.1"), "127.0.0.1")
        self.assertEqual(client_key("  ", "127.0.0.1"), "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
