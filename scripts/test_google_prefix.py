import unittest
from unittest.mock import patch

import google_prefix as prefix


class PrefixTests(unittest.TestCase):
    name = "google" + "a" * 16 + ".html"

    def test_invalid_file(self):
        for name in ("", "../" + self.name, "index.html", self.name + "/"):
            with self.assertRaises(ValueError):
                prefix.challenge(name)

    @patch.object(prefix, "api")
    @patch.object(prefix, "read_live")
    def test_www_only(self, read, api):
        site = {"type": "SITE", "identifier": "https://www.mcai-labs.com/"}
        read.return_value = "google-site-verification: " + self.name
        api.return_value = {"site": site}
        prefix.verify(self.name, "test")
        read.assert_called_once_with(site["identifier"] + self.name)
        api.assert_called_once_with("test", prefix.VERIFY, "POST", {"site": site})
        api.return_value = {"site": {"type": "INET_DOMAIN", "identifier": "mcai-labs.com"}}
        with self.assertRaises(RuntimeError):
            prefix.verify(self.name, "test")

    @patch.object(prefix.time, "sleep")
    @patch.object(prefix, "api")
    @patch.object(prefix, "read_live", return_value="stale")
    def test_no_claim_before_deployment(self, read, api, sleep):
        with self.assertRaises(RuntimeError):
            prefix.verify(self.name, "test")
        api.assert_not_called()

    @patch.object(prefix.time, "sleep")
    @patch.object(prefix, "api")
    def test_owner_propagation(self, api, sleep):
        api.side_effect = [{}, RuntimeError("Google HTTP 403"),
                           {"siteUrl": prefix.SITE, "permissionLevel": "siteOwner"}]
        prefix.register("test")
        self.assertEqual([c.args[2] for c in api.call_args_list], ["PUT", "GET", "GET"])
        self.assertTrue(all(c.args[1].endswith("/https%3A%2F%2Fwww.mcai-labs.com%2F")
                            for c in api.call_args_list))
