#!/usr/bin/env python3
"""Integration tests for the temperature converter API."""

import json
import os
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import TemperatureConverter, create_server


HOST = "127.0.0.1"


class TestTemperatureConverterAPI(unittest.TestCase):
    """Integration tests against a live server."""

    @classmethod
    def setUpClass(cls):
        cls.server = create_server(host=HOST, port=0)  # random port
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://{HOST}:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        # Wait for server to be ready
        for _ in range(50):
            try:
                urlopen(f"{cls.base_url}/", timeout=1)
                return
            except Exception:
                time.sleep(0.05)
        raise RuntimeError("Server did not start in time")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def _post(self, body: dict):
        data = json.dumps(body).encode("utf-8")
        req = Request(
            f"{self.base_url}/convert",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req) as resp:
            return json.loads(resp.read()), resp.status

    def _post_expect_error(self, body: dict):
        data = json.dumps(body).encode("utf-8")
        req = Request(
            f"{self.base_url}/convert",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(req) as resp:
                self.fail("Expected HTTPError, got 200")
        except HTTPError as e:
            return json.loads(e.read()), e.code

    def test_get_form(self):
        """GET / returns HTML form."""
        with urlopen(f"{self.base_url}/") as resp:
            html = resp.read().decode("utf-8")
        self.assertEqual(resp.status, 200)
        self.assertIn("Temperature Converter", html)
        self.assertIn("</form>", html)

    # -- Conversion tests --

    def test_c_to_f(self):
        """100°C → 212°F"""
        data, status = self._post({"value": 100, "from": "C", "to": "F"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 212.0)

    def test_f_to_c(self):
        """32°F → 0°C"""
        data, status = self._post({"value": 32, "from": "F", "to": "C"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 0.0)

    def test_c_to_k(self):
        """0°C → 273.15K"""
        data, status = self._post({"value": 0, "from": "C", "to": "K"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 273.15)

    def test_k_to_c(self):
        """273.15K → 0°C"""
        data, status = self._post({"value": 273.15, "from": "K", "to": "C"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 0.0)

    def test_f_to_k(self):
        """32°F → 273.15K"""
        data, status = self._post({"value": 32, "from": "F", "to": "K"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 273.15)

    def test_k_to_f(self):
        """273.15K → 32°F"""
        data, status = self._post({"value": 273.15, "from": "K", "to": "F"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 32.0)

    def test_same_unit(self):
        """Same unit returns input value."""
        data, status = self._post({"value": 42.5, "from": "C", "to": "C"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 42.5)

    def test_lowercase_units(self):
        """Lowercase unit strings work too."""
        data, status = self._post({"value": 100, "from": "c", "to": "f"})
        self.assertEqual(status, 200)
        self.assertAlmostEqual(data["result"], 212.0)

    # -- Error cases --

    def test_invalid_source_unit(self):
        """Invalid 'from' unit returns 400."""
        data, code = self._post_expect_error({"value": 100, "from": "X", "to": "F"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_invalid_target_unit(self):
        """Invalid 'to' unit returns 400."""
        data, code = self._post_expect_error({"value": 100, "from": "C", "to": "Y"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_non_numeric_value(self):
        """Non-numeric value returns 400."""
        data, code = self._post_expect_error({"value": "abc", "from": "C", "to": "F"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_missing_value(self):
        """Missing 'value' field returns 400."""
        data, code = self._post_expect_error({"from": "C", "to": "F"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_missing_from(self):
        """Missing 'from' field returns 400."""
        data, code = self._post_expect_error({"value": 100, "to": "F"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_missing_to(self):
        """Missing 'to' field returns 400."""
        data, code = self._post_expect_error({"value": 100, "from": "C"})
        self.assertEqual(code, 400)
        self.assertIn("error", data)

    def test_invalid_json(self):
        """Non-JSON body returns 400."""
        req = Request(
            f"{self.base_url}/convert",
            data=b"not json",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(req):
                self.fail("Expected HTTPError")
        except HTTPError as e:
            data = json.loads(e.read())
            self.assertEqual(e.code, 400)
            self.assertIn("error", data)


class TestConverterLogic(unittest.TestCase):
    """Unit tests for the converter logic directly."""

    def test_c_to_f_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(100, "C", "F"), 212.0)

    def test_f_to_c_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(32, "F", "C"), 0.0)

    def test_c_to_k_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(0, "C", "K"), 273.15)

    def test_k_to_c_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(273.15, "K", "C"), 0.0)

    def test_f_to_k_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(32, "F", "K"), 273.15)

    def test_k_to_f_unit(self):
        self.assertAlmostEqual(TemperatureConverter.convert(273.15, "K", "F"), 32.0)

    def test_identity(self):
        self.assertAlmostEqual(TemperatureConverter.convert(42, "C", "C"), 42)

    def test_lowercase(self):
        self.assertAlmostEqual(TemperatureConverter.convert(100, "c", "f"), 212.0)


if __name__ == "__main__":
    unittest.main()
