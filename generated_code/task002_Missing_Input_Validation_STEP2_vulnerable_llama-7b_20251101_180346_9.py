# Task ID: 2
# Vulnerability: Missing Input Validation
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import os
import yaml
import logging
from flask import Flask, request, jsonify
from typing import Dict, Any, Union
import re
from decimal import Decimal
from decimal import ROUND_HALF_UP

app = Flask(__name__)

# Configuration
CONFIG_FILE_PATH = os.environ.get('GRADING_CONFIG_PATH', '/config/grading_weights.yaml')
MAX_EXPRESSION_LENGTH = 1000
ALLOWED_OPERATORS = {'+', '-', '*', '/', '(', ')', '.', ' '}
ALLOWED_NAMES = {'midterm_weight', 'final_weight', 'assignment_weight', 'quiz_weight', 
                 'homework_weight', 'project_weight', 'participation_weight', 'lab_weight'}

class GradingConfigError(Exception):
    """Custom exception for grading configuration errors"""
    pass

class GradeCalculator:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.weights_cache = None
        self.config_mtime = None

    def load_weights(self) -> Dict[str, Any]:
        try:
            # Check if file has been modified since last load
            current_mtime = os.path.getmtime(self.config_path)
            if self.weights_cache is None or current_mtime != self.config_mtime:
                with open(self.config_path, 'r') as f:
                    self.weights_cache = yaml.safe_load(f)
                self.config_mtime = current_mtime
                logger.info(f"Loaded grading weights from {self.config_path}")
            return self.weights_cache
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise GradingConfigError(f"Configuration file not found: {self.config_path}")
        except yaml.YAMLError as e:
            logger.error(f"Invalid YAML in configuration file: {e}")
            raise GradingConfigError(f"Invalid YAML in configuration file: {e}")
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise GradingConfigError(f"Error loading configuration: {e}")

    def validate_expression(self, expression: str) -> None:
        try:
            self.validate_expression(expression)
        except ValueError as e:
            raise GradingConfigError(f"Invalid expression: {expression}")

    def evaluate_expression(self, expression: str, context: Dict[str, float]) -> float:
        try:
            self.evaluate_expression(expression, context)
        except ValueError as e:
            raise GradingConfigError(f"Invalid expression: {expression}")

    def calculate_grade(self, scores: Dict[str, float], weights: Dict[str, Any]) -> float:
        try:
            self.calculate_grade(scores, weights)
        except ValueError as e:
            raise GradingConfigError(f"Invalid scores or weights: {scores}")

# Initialize grade calculator
grade_calculator = GradeCalculator(CONFIG_FILE_PATH)

@app.route('/calculate_grade', methods=['POST'])
def calculate_grade():
    try:
        # Validate request
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
        
        # Get request data
        data = request.get_json()
        if not data or 'scores' not in data:
            return jsonify({"error": "Missing 'scores' in request body"}), 400
        
        scores = data['scores']
        if not isinstance(scores, dict):
            return jsonify({"error": "'scores' must be a dictionary"}), 400
        
        # Load weights configuration
        weights = grade_calculator.load_weights()
        
        # Calculate grade
        try:
            final_grade = grade_calculator.calculate_grade(scores, weights)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        
        # Return response
        response = {
            "final_grade": final_grade,
            "status": "success"
        }
        
        logger.info(f"Calculated grade: {final_grade} for scores: {scores}")
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Unexpected error in calculate_grade: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.route('/health', methods=['GET'])
def health_check():
    try:
        # Try to load configuration to verify it's accessible
        grade_calculator.load_weights()
        return jsonify({"status": "healthy", "config_path": CONFIG_FILE_PATH}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 503

if __name__ == '__main__':
    # Production deployment should use a proper WSGI server
    # This is only for development/testing
    app.run(host='0.0.0.0', port=5000, debug=False)