import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from application_health_checker import check_url


class StatusHandler(BaseHTTPRequestHandler):
    status_code = 200

    def do_GET(self):
        self.send_response(self.status_code)
        self.end_headers()

    def log_message(self, format, *args):
        pass


class ApplicationHealthCheckerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), StatusHandler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever)
        cls.server_thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join()

    def test_expected_status_is_up(self):
        StatusHandler.status_code = 200

        self.assertEqual(check_url(self.url, 2, 200), (True, 200, None))

    def test_unexpected_status_is_down(self):
        StatusHandler.status_code = 503

        self.assertEqual(check_url(self.url, 2, 200), (False, 503, None))


if __name__ == "__main__":
    unittest.main()
