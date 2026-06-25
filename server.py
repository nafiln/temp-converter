#!/usr/bin/env python3
"""Temperature Converter HTTP API — Python standard library only."""

import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


class TemperatureConverter:
    """Static conversion methods between Celsius, Fahrenheit, and Kelvin."""

    SCALES = {"C", "F", "K"}

    @staticmethod
    def convert(value: float, from_unit: str, to_unit: str) -> float:
        from_u = from_unit.upper()
        to_u = to_unit.upper()

        if from_u == to_u:
            return value

        # Convert to Celsius first
        if from_u == "F":
            celsius = (value - 32) * 5 / 9
        elif from_u == "K":
            celsius = value - 273.15
        else:  # C
            celsius = value

        # Convert from Celsius to target
        if to_u == "F":
            return celsius * 9 / 5 + 32
        elif to_u == "K":
            return celsius + 273.15
        else:  # C
            return celsius


class ConversionHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the temperature converter."""

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._serve_form()
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/convert":
            self._handle_convert()
        else:
            self._send_json(404, {"error": "Not found"})

    def _serve_form(self):
        html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Temperature Converter</title>
  <style>
    body { font-family: -apple-system, sans-serif; max-width: 400px; margin: 40px auto; padding: 0 20px; }
    h1 { color: #333; }
    label { display: block; margin-top: 12px; font-weight: 600; }
    input, select { width: 100%; padding: 8px; margin-top: 4px; box-sizing: border-box; }
    button { margin-top: 16px; padding: 10px 20px; background: #0070f3; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 16px; }
    button:hover { background: #005bb5; }
    #result { margin-top: 20px; font-size: 18px; font-weight: 600; color: #0070f3; }
  </style>
</head>
<body>
  <h1>Temperature Converter</h1>
  <form id="convertForm">
    <label for="value">Value</label>
    <input type="number" id="value" name="value" step="any" required>

    <label for="from">From</label>
    <select id="from" name="from">
      <option value="C">Celsius (°C)</option>
      <option value="F">Fahrenheit (°F)</option>
      <option value="K">Kelvin (K)</option>
    </select>

    <label for="to">To</label>
    <select id="to" name="to">
      <option value="F">Fahrenheit (°F)</option>
      <option value="C">Celsius (°C)</option>
      <option value="K">Kelvin (K)</option>
    </select>

    <button type="submit">Convert</button>
  </form>
  <div id="result"></div>

  <script>
    document.getElementById('convertForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const value = parseFloat(document.getElementById('value').value);
      const from = document.getElementById('from').value;
      const to = document.getElementById('to').value;
      try {
        const res = await fetch('/convert', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({value, from, to})
        });
        const data = await res.json();
        if (res.ok) {
          document.getElementById('result').textContent = `${value}°${from} = ${data.result}°${to}`;
        } else {
          document.getElementById('result').textContent = 'Error: ' + data.error;
        }
      } catch (err) {
        document.getElementById('result').textContent = 'Error: ' + err.message;
      }
    });
  </script>
</body>
</html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html.encode("utf-8"))))
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _handle_convert(self):
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_json(400, {"error": "Request body is required"})
            return

        raw_body = self.rfile.read(content_length)
        try:
            body = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON in request body"})
            return

        if not isinstance(body, dict):
            self._send_json(400, {"error": "Request body must be a JSON object"})
            return

        value = body.get("value")
        from_unit = body.get("from")
        to_unit = body.get("to")

        errors = []
        if value is None:
            errors.append("'value' is required")
        elif not isinstance(value, (int, float)):
            errors.append("'value' must be a number")

        if not from_unit or not isinstance(from_unit, str):
            errors.append("'from' is required and must be a string")
        elif from_unit.upper() not in TemperatureConverter.SCALES:
            errors.append(f"Unknown unit '{from_unit}'. Use C, F, or K")

        if not to_unit or not isinstance(to_unit, str):
            errors.append("'to' is required and must be a string")
        elif to_unit.upper() not in TemperatureConverter.SCALES:
            errors.append(f"Unknown unit '{to_unit}'. Use C, F, or K")

        if errors:
            self._send_json(400, {"error": "; ".join(errors)})
            return

        try:
            result = TemperatureConverter.convert(float(value), str(from_unit), str(to_unit))
            self._send_json(200, {"result": result})
        except Exception as e:
            self._send_json(400, {"error": str(e)})

    def _send_json(self, status: int, data: dict):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """Suppress default request logging."""
        pass


def create_server(host="", port=8080) -> HTTPServer:
    server = HTTPServer((host, port), ConversionHandler)
    return server


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = create_server(port=port)
    print(f"Serving temperature converter on port {port}...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()
