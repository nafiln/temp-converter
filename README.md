# Temperature Converter

A minimal HTTP API for converting between Celsius, Fahrenheit, and Kelvin — Python standard library only, zero dependencies.

## Run

```bash
PORT=8080 python3 server.py
```

Open `http://localhost:8080` in your browser to use the web form, or send API requests:

```bash
# Convert 100°C to Fahrenheit
curl -s http://localhost:8080/convert \
  -H "Content-Type: application/json" \
  -d '{"value": 100, "from": "C", "to": "F"}'
# → {"result": 212.0}

# Error on invalid unit
curl -s http://localhost:8080/convert \
  -H "Content-Type: application/json" \
  -d '{"value": 100, "from": "X", "to": "F"}'
# → {"error": "Unknown unit 'X'. Use C, F, or K"}

# Error on non-numeric value
curl -s http://localhost:8080/convert \
  -H "Content-Type: application/json" \
  -d '{"value": "abc", "from": "C", "to": "F"}'
# → {"error": "'value' must be a number"}
```

## Test

```bash
python3 test_server.py
```
