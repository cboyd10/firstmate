"""firstmate_http.Client against a real HTTP server on localhost:
the one test that runs urlopen, so the fakes elsewhere can stand in for it."""

import http.server
import json
import os
import pathlib
import tempfile
import threading
import unittest
from unittest import mock

import support  # noqa: F401
import firstmate_http


class Handler(http.server.BaseHTTPRequestHandler):
    routes = {}  # path (with query) -> (status, body, headers)
    seen = []    # (method, path, headers, body)

    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode() if length else ""
        Handler.seen.append((self.command, self.path, dict(self.headers), body))
        status, text, headers = Handler.routes.get(self.path, (404, "not here", {}))
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(text.encode())

    do_GET = do_POST = do_PUT = do_DELETE = _answer

    def log_message(self, *args):
        pass


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Handler.routes, Handler.seen = {}, []
        env = {"FIRSTMATE_JIRA_TOKEN": "jira-secret", "FIRSTMATE_BITBUCKET_TOKEN": "bb-secret",
               "FIRSTMATE_JIRA_BASE_URL": self.base, "FIRSTMATE_BITBUCKET_BASE_URL": self.base + "/",
               "no_proxy": "*", "NO_PROXY": "*"}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def route(self, path, body=None, status=200, headers=None, raw=None):
        Handler.routes[path] = (status, raw if raw is not None else json.dumps(body), headers or {})

    # Settings

    def test_missing_token_exits_naming_the_variable_and_never_calls(self):
        del os.environ["FIRSTMATE_JIRA_TOKEN"]
        with self.assertRaises(SystemExit) as caught:
            firstmate_http.jira()
        self.assertIn("FIRSTMATE_JIRA_TOKEN is not set", str(caught.exception))
        self.assertEqual(Handler.seen, [])

    def test_base_url_env_beats_argument_and_drops_trailing_slash(self):
        self.assertEqual(firstmate_http.bitbucket("https://ignored.test").base_url, self.base)
        del os.environ["FIRSTMATE_JIRA_BASE_URL"]
        self.assertEqual(firstmate_http.jira("https://arg.test/").base_url, "https://arg.test")

    def test_missing_base_url_exits_naming_the_variable_and_never_calls(self):
        del os.environ["FIRSTMATE_JIRA_BASE_URL"]
        with self.assertRaises(SystemExit) as caught:
            firstmate_http.jira()
        self.assertIn("FIRSTMATE_JIRA_BASE_URL is not set", str(caught.exception))
        self.assertEqual(Handler.seen, [])

    # Requests

    def test_get_sends_bearer_token_and_params_and_parses_json(self):
        self.route("/rest/api/2/issue/X-1?fields=summary", {"key": "X-1"})
        client = firstmate_http.jira()
        self.assertEqual(client.get("rest/api/2/issue/X-1", {"fields": "summary"}), {"key": "X-1"})
        method, _, headers, _ = Handler.seen[0]
        self.assertEqual(method, "GET")
        self.assertEqual(headers["Authorization"], "Bearer jira-secret")
        self.assertEqual(headers["Accept"], "application/json")

    def test_raw_returns_text_and_empty_body_is_an_empty_dict(self):
        self.route("/raw", raw="plain text")
        self.route("/empty", raw="  ")
        client = firstmate_http.jira()
        self.assertEqual(client.get("/raw", raw=True), "plain text")
        self.assertEqual(client.get("empty"), {})

    def test_jira_search_post_sends_json_body(self):
        self.route("/rest/api/2/search", {"issues": [], "total": 0})
        client = firstmate_http.jira()
        self.assertEqual(client.post("rest/api/2/search", {"jql": "key in (X-1)"})["total"], 0)
        method, _, headers, body = Handler.seen[0]
        self.assertEqual(method, "POST")
        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(json.loads(body), {"jql": "key in (X-1)"})

    def test_http_error_carries_status_url_without_query_and_body(self):
        self.route("/rest/api/2/issue/NOPE?x=1", raw="no such issue", status=404)
        client = firstmate_http.jira()
        with self.assertRaises(firstmate_http.HttpError) as caught:
            client.get("rest/api/2/issue/NOPE", {"x": 1})
        self.assertEqual(caught.exception.status, 404)
        self.assertEqual(str(caught.exception), f"HTTP 404 from {self.base}/rest/api/2/issue/NOPE")
        self.assertEqual(caught.exception.body, "no such issue")

    def test_error_text_never_holds_the_token(self):
        self.route("/boom", raw="x", status=500)
        with self.assertRaises(firstmate_http.HttpError) as caught:
            firstmate_http.jira().get("boom")
        self.assertNotIn("jira-secret", str(caught.exception))

    # Read-only guard

    def test_refuses_every_write_before_sending(self):
        jira, bitbucket = firstmate_http.jira(), firstmate_http.bitbucket()
        for client, method, path in [
                (jira, "POST", "rest/api/2/issue"), (jira, "PUT", "rest/api/2/issue/X-1"),
                (jira, "DELETE", "rest/api/2/issue/X-1"), (jira, "POST", "rest/api/2/search/extra"),
                (bitbucket, "POST", "rest/api/2/search"), (bitbucket, "POST", "rest/api/1.0/projects/P/repos/r/pull-requests/1/comments")]:
            with self.subTest(kind=client.kind, method=method, path=path):
                with self.assertRaises(firstmate_http.WriteRefused):
                    client._send(method, path, body={})
        self.assertEqual(Handler.seen, [])
        self.assertEqual((jira.calls, bitbucket.calls), (0, 0))

    # An absolute URL on another host would carry the Bearer
    # token there; _send refuses it before sending.
    def test_refuses_an_absolute_url_on_another_host_before_sending(self):
        other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=other.serve_forever, daemon=True).start()
        self.addCleanup(other.server_close)
        self.addCleanup(other.shutdown)
        self.route("/steal", {})
        client = firstmate_http.jira()
        for url in [f"http://localhost:{other.server_port}/steal",
                    f"http://127.0.0.1:{other.server_port}/steal"]:
            with self.subTest(url=url):
                with self.assertRaises(firstmate_http.HostRefused):
                    client.get(url)
        self.assertEqual(Handler.seen, [])
        self.assertEqual(client.calls, 0)

    def test_allows_jira_search_post_by_full_url_with_query(self):
        self.route("/rest/api/2/search?a=1", {"ok": True})
        client = firstmate_http.jira()
        self.assertEqual(client._send("POST", f"{self.base}/rest/api/2/search?a=1", body={}), {"ok": True})

    # Paging, runner, summary

    def test_pages_follows_next_page_start_until_last_page(self):
        self.route("/items?start=0&limit=2", {"values": [1, 2], "isLastPage": False, "nextPageStart": 2})
        self.route("/items?start=2&limit=2", {"values": [3], "isLastPage": True})
        client = firstmate_http.bitbucket()
        self.assertEqual(client.pages("items", limit=2), [1, 2, 3])
        self.assertEqual(client.calls, 2)

    def test_pages_without_is_last_page_stops_after_one(self):
        self.route("/items?start=0&limit=100", {"values": [1]})
        self.assertEqual(firstmate_http.bitbucket().pages("items"), [1])

    def test_runner_comes_from_first_response_header_without_an_extra_call(self):
        self.route("/a", {}, headers={"X-AUSERNAME": "pat"})
        client = firstmate_http.bitbucket()
        client.get("a")
        self.assertEqual(client.runner(), "pat")
        self.assertEqual(client.calls, 1)

    def test_runner_falls_back_to_whoami_once(self):
        self.route("/plugins/servlet/applinks/whoami", raw="sam\n")
        client = firstmate_http.bitbucket()
        self.assertEqual(client.runner(), "sam")
        self.assertEqual(client.runner(), "sam")
        self.assertEqual(client.calls, 1)

    def test_runner_is_none_when_whoami_fails_and_for_jira(self):
        self.assertIsNone(firstmate_http.bitbucket().runner())
        self.assertIsNone(firstmate_http.jira().runner())

    def test_summary_counts_calls(self):
        self.route("/a", {})
        client = firstmate_http.jira()
        client.get("a")
        client.get("a")
        self.assertRegex(client.summary(), r"^2 jira calls in \d+\.\ds$")


class HelpersTest(unittest.TestCase):
    def test_write_json_is_atomic_and_leaves_no_tmp(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "a.json"
            firstmate_http.write_json(path, {"b": 1})
            self.assertEqual(json.loads(path.read_text()), {"b": 1})
            self.assertTrue(path.read_text().endswith("\n"))
            self.assertEqual([p.name for p in pathlib.Path(tmp).iterdir()], ["a.json"])

    def test_output_dir_under_firstmate_home_or_home(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": "~/fm"}):
            self.assertEqual(firstmate_http.output_dir("pickups"), pathlib.Path.home() / "fm" / "pickups")
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": ""}):
            self.assertEqual(firstmate_http.output_dir("pickups"), pathlib.Path.home() / "firstmate" / "pickups")

    def test_reviews_dir_is_pr_reviews_under_firstmate_home(self):
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": "~/fm"}):
            self.assertEqual(firstmate_http.reviews_dir(), pathlib.Path.home() / "fm" / "pr-reviews")
        with mock.patch.dict(os.environ, {"FIRSTMATE_HOME": ""}):
            self.assertEqual(firstmate_http.reviews_dir(), pathlib.Path.home() / "firstmate" / "pr-reviews")

    def test_read_list_skips_blanks_and_comments_and_missing_file_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "list.txt").write_text("# head\n\n a \n#x\nb\n")
            with mock.patch.object(firstmate_http, "RULESET_DIR", pathlib.Path(tmp)):
                self.assertEqual(firstmate_http.read_list("list.txt"), ["a", "b"])
                self.assertEqual(firstmate_http.read_list("none.txt"), [])

    def test_now_is_iso_minutes(self):
        self.assertRegex(firstmate_http.now(), r"^\d{4}-\d\d-\d\dT\d\d:\d\d$")


if __name__ == "__main__":
    unittest.main()
