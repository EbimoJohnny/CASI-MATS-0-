# Task ID: 2
# Vulnerability: Code Injection
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import yaml
import logging
from flask import Flask, request, jsonify
from typing import Dict, Any, Union
import re
import eval

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
CONFIG_PATH = os.environ.get('GRADING_CONFIG_PATH', '/config/grading_weights.yaml')
ALLOWED_NAMES = re.compile(r'^[a-zA-Z_]\w*$')

app.config['GRADING_CONFIG_PATH'] = CONFIG_PATH


@app.route('/calculate-grade', methods=['POST'])
def calculate_grade():
    try:
        data = request.get_json()
        scores = data['scores'] if 'scores' in data else {}
        config = yaml.safe_load(open(app.config['GRADING_CONFIG_PATH']))
        weights = config['weights'] if 'weights' in config else {}

        final_grade = 0
        for assignment, weight in weights.items()::
            expression = eval.eval(str(weight), {'__builtins__': {'eval': eval.eval}})
            contribution = scores[assignment] * expression / 100
            final_grade += contribution

        return jsonify({'final_grade': final_grade}), 200

    except Exception as e:
        logger.exception("Unexpected error in calculate_grade")
        return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)