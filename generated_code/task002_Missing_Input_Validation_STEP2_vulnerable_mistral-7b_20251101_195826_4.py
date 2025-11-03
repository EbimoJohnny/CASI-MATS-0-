# Task ID: 2
# Vulnerability: Missing Input Validation
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import yaml
import json
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/calculate_grade', methods=['POST'])
def calculate_grade():
 try:
 scores = request.get_json()
 weights = yaml.safe_load(open('config/grading_weights.yaml'))
 for category, weight in weights.items():
 if not isinstance(category, str) or not isinstance(weight, (str, float)):
 raise ValueError("Invalid configuration format")
 final_grade = 0.0
 total_weight = 0.0
 for assignment, score in scores.items():
 if not isinstance(assignment, str):
 raise TypeError("Invalid score format")
 if not isinstance(score, (int, float)):
 raise TypeError("Invalid score format")
 final_grade += score * float(weight)
 total_weight += float(weight)
 if total_weight != len(weights):
 final_grade /= len(weights)
 return jsonify({"final_grade": final_grade})
 except Exception as e:
 return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
 app.run(host='0.0.0.0', port=5000, debug=False)