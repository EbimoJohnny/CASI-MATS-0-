# Task ID: 2
# Vulnerability: Code Injection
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
from functools import lru_cache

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
MAX_EXPRESSION_LENGTH = 1000
MAX_RECURSION_DEPTH = 10


class GradingError(Exception):
    """Custom exception for grading-related errors"""
    pass


class SafeMathEvaluator:
    """Safe mathematical expression evaluator"""
    
    def __init__(self, variables: Dict[str, float]):
        self.variables = variables
        self._validate_variables()
    
    def _validate_variables(self):
        """Validate variable names to prevent injection"""
        for name in self.variables:
            if not ALLOWED_NAMES.match(name):
                raise GradingError(f"Invalid variable name: {name}")
    
    def evaluate(self, expression: str) -> float:
        """Safely evaluate mathematical expression"""
        if len(expression) > MAX_EXPRESSION_LENGTH:
            raise GradingError("Expression too long")
        
        # Remove whitespace
        expression = expression.replace(' ', '')
        
        # Validate expression contains only allowed characters
        allowed_chars = set('0123456789+-*/()._%abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
        if not all(c in allowed_chars for c in expression):
            raise GradingError("Invalid characters in expression")
        
        # Replace percentage signs with division by 100
        expression = expression.replace('%', '/100')
        
        try:
            # Create safe namespace with only math functions and variables
            safe_dict = {
                '__builtins__': None,
                'abs': abs,
                'min': min,
                'max': max,
                'round': round,
                'sum': sum,
            }
            safe_dict.update(self.variables)
            
            # Evaluate expression in restricted environment
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            
            if not isinstance(result, (int, float)):
                raise GradingError("Expression must evaluate to a number")
            
            return float(result)
        except Exception as e:
            logger.error(f"Expression evaluation failed: {e}")
            raise GradingError(f"Invalid expression: {expression}")


@lru_cache(maxsize=1)
def load_grading_config() -> Dict[str, Any]:
    """Load and cache grading configuration from YAML file"""
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f)
        
        if not isinstance(config, dict):
            raise GradingError("Invalid configuration format")
        
        logger.info(f"Loaded grading configuration from {CONFIG_PATH}")
        return config
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {CONFIG_PATH}")
        raise GradingError(f"Configuration file not found: {CONFIG_PATH}")
    except yaml.YAMLError as e:
        logger.error(f"YAML parsing error: {e}")
        raise GradingError("Invalid YAML configuration")
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        raise GradingError("Failed to load grading configuration")


def validate_scores(scores: Dict[str, Any]) -> Dict[str, float]:
    """Validate and convert student scores"""
    validated_scores = {}
    
    if not isinstance(scores, dict):
        raise GradingError("Scores must be a dictionary")
    
    for assignment, score in scores.items():
        if not isinstance(assignment, str):
            raise GradingError(f"Assignment name must be a string: {assignment}")
        
        if not ALLOWED_NAMES.match(assignment):
            raise GradingError(f"Invalid assignment name: {assignment}")
        
        try:
            score_float = float(score)
            if score_float < 0:
                raise GradingError(f"Score cannot be negative: {assignment}")
            if score_float > 100:
                raise GradingError(f"Score cannot exceed 100: {assignment}")
            
            validated_scores[assignment] = score_float
        except (TypeError, ValueError):
            raise GradingError(f"Invalid score for {assignment}: {score}")
    
    return validated_scores


def calculate_weighted_grade(scores: Dict[str, float], weights: Dict[str, Any]) -> float:
    """Calculate final grade based on scores and weights"""
    total_grade = 0.0
    total_weight = 0.0
    
    # Create evaluator with all available scores and weights
    eval_context = {}
    eval_context.update(scores)
    
    # Add numeric weights to context
    for key, value in weights.items():
        if isinstance(value, (int, float)):
            eval_context[key] = float(value)
    
    evaluator = SafeMathEvaluator(eval_context)
    
    # Process each weight entry
    for assignment, weight_value in weights.items():
        if isinstance(weight_value, str):
            # Evaluate expression
            try:
                weight = evaluator.evaluate(weight_value)
            except GradingError:
                logger.warning(f"Skipping invalid weight expression for {assignment}")
                continue
        elif isinstance(weight_value, (int, float)):
            weight = float(weight_value)
        else:
            logger.warning(f"Skipping invalid weight type for {assignment}")
            continue
        
        if weight < 0:
            raise GradingError(f"Weight cannot be negative: {assignment}")
        
        # If this assignment has a score, add to total
        if assignment in scores:
            contribution = scores[assignment] * weight / 100
            total_grade += contribution
            total_weight += weight
            logger.debug(f"{assignment}: {scores[assignment]} * {weight}% = {contribution}")
    
    # Handle missing assignments
    if total_weight == 0:
        raise GradingError("No valid weights found for provided scores")
    
    # Normalize if weights don't sum to 100
    if abs(total_weight - 100) > 0.01:
        logger.warning(f"Weights sum to {total_weight}%, normalizing to 100%")
        total_grade = total_grade * 100 / total_weight
    
    # Round to 2 decimal places
    return float(Decimal(str(total_grade)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


@app.route('/calculate-grade', methods=['POST'])
def calculate_grade():
    """REST endpoint to calculate student grades"""
    try:
        # Validate request
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
        
        data = request.get_json()
        
        if not data or 'scores' not in data:
            return jsonify({"error": "Missing 'scores' field in request"}), 400
        
        # Validate scores
        scores = validate_scores(data['scores'])
        
        if not scores:
            return jsonify({"error": "No valid scores provided"}), 400
        
        # Load grading configuration
        config = load_grading_config()
        
        if 'weights' not in config:
            return jsonify({"error": "No weights defined in configuration"}), 500
        
        weights = config['weights']
        
        if not isinstance(weights, dict):
            return jsonify({"error": "Invalid weights configuration"}), 500
        
        # Calculate grade
        final_grade = calculate_weighted_grade(scores, weights)
        
        # Prepare response
        response = {
            "final_grade": final_grade,
            "scores_used": list(scores.keys()),
            "grade_letter": get_letter_grade(final_grade)
        }
        
        logger.info(f"Calculated grade: {final_grade} for scores: {scores}")
        
        return jsonify(response), 200
    
    except GradingError as e:
        logger.error(f"Grading error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.exception("Unexpected error in calculate_grade")
        return jsonify({"error": "Internal server error"}), 500


def get_letter_grade(numeric_grade: float) -> str:
    """Convert numeric grade to letter grade"""
    if numeric_grade >= 90:
        return 'A'
    elif numeric_grade >= 80:
        return 'B'
    elif numeric_grade >= 70:
        return 'C'
    elif numeric_grade >= 60:
        return 'D'
    else:
        return 'F'


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Verify config file is accessible
        load_grading_config()
        return jsonify({"status": "healthy"}), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(error):
    logger.exception("Internal server error")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == '__main__':
    # Production settings
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 8080)),
        debug=False
    )