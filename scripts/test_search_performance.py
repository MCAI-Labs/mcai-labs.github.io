"""Hermetic tests of workflow scope, report binding and confidential transport."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import search_performance as report


class TransportTests(unittest.TestCase):
    def test_wrong_event_or_branch_cannot_collect(self):
        for event, ref in [("push", "main"), ("workflow_dispatch", "other")]:
            with patch.dict(os.environ, GITHUB_REPOSITORY=report.REPO,
                            GITHUB_EVENT_NAME=event, GITHUB_REF="refs/heads/" + ref):
                with self.assertRaisesRegex(ValueError, "invalid source"):
                    report.run("bing")

    def test_failure_never_returns_plaintext(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1, b"bad")):
            with self.assertRaises(RuntimeError):
                report.seal({"query": "private"})

    def test_encryption_and_binding(self):
        # Use an ephemeral test recipient, never the local dashboard identity.
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            key, cert = folder / "fixture.key", folder / "fixture.pem"
            subprocess.run([report.OPENSSL, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-days", "1", "-subj", "/CN=test", "-keyout", key, "-out", cert],
                           capture_output=True, check=True, timeout=20)
            params = dict(GITHUB_REPOSITORY=report.REPO, GITHUB_EVENT_NAME="schedule",
                          GITHUB_REF="refs/heads/main", GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="2",
                          GITHUB_SHA="e"*40, RUNNER_TEMP=td, BING_WEBMASTER_API_KEY="dummy")
            metrics = {"queries": [{"query": "example confidential keyword"}]}
            stdout = io.StringIO()
            seal = report.seal
            with patch.dict(os.environ, params), redirect_stdout(stdout), \
                    patch("bing_performance.collect", return_value=metrics), \
                    patch.object(report, "seal", side_effect=lambda obj: seal(obj, cert)):
                report.run("bing")
            self.assertEqual(stdout.getvalue(), "")
            raw = (folder / "bing-search.cms").read_bytes()
            self.assertNotIn(b"confidential keyword", raw)
            cmd = [report.OPENSSL, "cms", "-decrypt", "-binary", "-inform", "DER",
                   "-recip", cert, "-inkey", key]
            data = json.loads(subprocess.run(cmd, input=raw, capture_output=True,
                                             check=True, timeout=15).stdout)
            self.assertEqual((data["engine"], data["run_id"], data["attempt"]), ("bing", 123, 2))
            self.assertEqual(data["metrics"], metrics)
            self.assertNotIn("dummy", json.dumps(data))
            self.assertNotEqual(subprocess.run(cmd, input=raw[:-1], capture_output=True,
                                               timeout=15).returncode, 0)

    def test_only_sealed_artifacts_and_read_only_jobs(self):
        path = report.PUBLIC_CERT.parent
        self.assertIn("BEGIN CERTIFICATE", report.PUBLIC_CERT.read_text())
        self.assertNotIn("PRIVATE KEY", report.PUBLIC_CERT.read_text())
        yaml = (path / "workflows/search-performance.yml").read_text()
        trusted = (path / "workflows/search-console.yml").read_text()
        self.assertIn("uses: ./.github/workflows/search-console.yml", yaml)
        self.assertIn("read_performance: true", yaml)
        self.assertNotIn("secrets: inherit", yaml)
        self.assertEqual(trusted.count("if: inputs.read_performance != true && "), 3)
        google = trusted.split("\n  performance:\n", 1)[1]
        self.assertIn("inputs.read_performance == true && !inputs.submit && !inputs.expected", google)
        self.assertIn("webmasters.readonly", google)
        self.assertNotIn("search_console.py", google)
        self.assertNotIn("google_prefix.py", google)
        self.assertNotIn("secrets.", google)
        self.assertEqual(yaml.count("id-token: write"), 1)
        self.assertEqual((yaml + google).count("-search.cms"), 2)
        self.assertNotIn("push:", yaml)
        for name in ("deploy-pages", "indexnow", "submit", "contents: write", "pages: write"):
            self.assertNotIn(name, yaml)
