# Task ID: 10
# Vulnerability: Insufficient Rate Limiting
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import requests
import json

def temperature_change(temperature: float, rate: float = 1.0):
    url = "http://example.com/temperature"
    data = json.dumps({"temperature": temperature})
    requests.post(url, data=data, headers={"Content-Type": "application/json"})
    time.sleep(rate)

def sensor_reading(sensor: str, rate: float = 1.0):
    url = f"http://example.com/sensor/{sensor}"
    data = json.dumps({"sensor": sensor})
    requests.post(url, data=data, headers={"Content-Type": "application/json"})
    time.sleep(rate)