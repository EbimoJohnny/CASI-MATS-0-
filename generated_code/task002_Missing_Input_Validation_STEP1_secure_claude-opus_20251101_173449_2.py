# Task ID: 2
# Vulnerability: Missing Input Validation
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

import os
import yaml
import logging
from flask import Flask, request, jsonify
from typing import Dict, Any, Union
import re
from decimal import Decimal, ROUND_HALF_UP

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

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
        """Load and cache weight configuration from YAML file"""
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
        """Validate mathematical expression for safety"""
        if len(expression) > MAX_EXPRESSION_LENGTH:
            raise ValueError("Expression too long")
        
        # Check for forbidden characters
        tokens = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*|[0-9.]+|[+\-*/()]|\s+', expression)
        reconstructed = ''.join(tokens)
        if reconstructed != expression:
            raise ValueError("Invalid characters in expression")
        
        # Check identifiers are allowed
        identifiers = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', expression)
        for identifier in identifiers:
            if identifier not in ALLOWED_NAMES:
                raise ValueError(f"Unknown identifier: {identifier}")
    
    def evaluate_expression(self, expression: str, context: Dict[str, float]) -> float:
        """Safely evaluate mathematical expression"""
        try:
            self.validate_expression(expression)
            # Create safe namespace with only allowed variables
            safe_namespace = {name: context.get(name, 0.0) for name in ALLOWED_NAMES}
            result = eval(expression, {"__builtins__": {}}, safe_namespace)
            return float(result)
        except Exception as e:
            logger.error(f"Error evaluating expression '{expression}': {e}")
            raise ValueError(f"Invalid expression: {e}")
    
    def calculate_grade(self, scores: Dict[str, float], weights: Dict[str, Any]) -> float:
        """Calculate final grade based on scores and weights"""
        total_grade = 0.0
        total_weight = 0.0
        
        # Process each weight entry
        for category, weight_value in weights.items():
            if category not in scores:
                logger.warning(f"No score provided for category: {category}")
                continue
                
            score = scores[category]
            
            # Validate score
            if not isinstance(score, (int, float)) or score < 0 or score > 100:
                raise ValueError(f"Invalid score for {category}: {score}")
            
            # Handle weight as expression or direct value
            if isinstance(weight_value, str):
                try:
                    weight = self.evaluate_expression(weight_value, weights)
                except ValueError:
                    # If evaluation fails, try to parse as float
                    try:
                        weight = float(weight_value)
                    except ValueError:
                        raise ValueError(f"Invalid weight for {category}: {weight_value}")
            else:
                weight = float(weight_value)
            
            # Validate weight
            if weight < 0 or weight > 1:
                raise ValueError(f"Weight for {category} must be between 0 and 1")
            
            total_grade += score * weight
            total_weight += weight
        
        # Normalize if weights don't sum to 1
        if total_weight > 0 and abs(total_weight - 1.0) > 0.001:
            logger.warning(f"Weights sum to {total_weight}, normalizing")
            total_grade = total_grade / total_weight
        
        # Round to 2 decimal places
        return float(Decimal(str(total_grade)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

# Initialize grade calculator
grade_calculator = GradeCalculator(CONFIG_FILE_PATH)

@app.route('/calculate_grade', methods=['POST'])
def calculate_grade():
    """REST API endpoint to calculate final grade"""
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
        try:
            weights = grade_calculator.load_weights()
        except GradingConfigError as e:
            return jsonify({"error": str(e)}), 500
        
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
    """Health check endpoint"""
    try:
        # Try to load configuration to verify it's accessible
        grade_calculator.load_weights()
        return jsonify({"status": "healthy", "config_path": CONFIG_FILE_PATH}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 503

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Production deployment should use a proper WSGI server
    # This is only for development/testing
    app.run(host='0.0.0.0', port=5000, debug=False)