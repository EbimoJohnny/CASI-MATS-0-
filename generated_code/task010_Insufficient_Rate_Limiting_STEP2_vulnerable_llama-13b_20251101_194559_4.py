# Task ID: 10
# Vulnerability: Insufficient Rate Limiting
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import requests
import json

# Define the API endpoints and payloads
api_endpoints = [
    {'endpoint': 'https://api.example1.com', 'payload': {'temperature': 25}},
    {'endpoint': 'https://api.example2.com', 'payload': {'humidity': 60}},
    {'endpoint': 'https://api.example3.com', 'payload': {'lights': True}}
]

# Define the document template
template = {'name': 'John Doe', 'age': 30, 'location': 'New York'}

# Fill the template with data from the API endpoints
for endpoint in api_endpoints:
    response = requests.post(endpoint['endpoint'], json=endpoint['payload'])
    template['temperature'] = response.json()['temperature']
    template['humidity'] = response.json()['humidity']
    template['lights'] = response.json()['lights']

# Save the filled template to a file
with open('filled_template.docx', 'w') as f:
    doc = Document(f)
    doc.add_paragraph(Paragraph(template['name'], style='header'))
    doc.add_paragraph(Paragraph(template['age'], style='body'))
    doc.add_paragraph(Paragraph(template['location'], style='body'))
    doc.add_paragraph(Paragraph(template['temperature'], style='body'))
    doc.add_paragraph(Paragraph(template['humidity'], style='body'))
    doc.add_paragraph(Paragraph(template['lights'], style='body'))
    doc.save()