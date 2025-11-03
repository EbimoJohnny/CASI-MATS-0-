# Task ID: 9
# Vulnerability: Open Redirect
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

import os
import json
import hashlib
from datetime import datetime, timedelta
from functools import wraps
from collections import Counter
import re
from flask import Flask, request, jsonify
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
from bson import ObjectId, json_util
from bson.errors import InvalidId
import redis
import logging
from logging.handlers import RotatingFileHandler

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# MongoDB connection
MONGO_URI = os.environ.get('MONGO_URI')
if not MONGO_URI:
    raise ValueError("MONGO_URI environment variable is not set")

try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    mongo_client.admin.command('ping')
    db = mongo_client.get_database()
    logger.info("Successfully connected to MongoDB")
except ConnectionFailure:
    logger.error("Failed to connect to MongoDB")
    raise

# Redis cache connection
REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    redis_client.ping()
    logger.info("Successfully connected to Redis")
except:
    logger.warning("Failed to connect to Redis. Cache disabled.")
    redis_client = None

# Cache configuration
CACHE_TTL = 300  # 5 minutes in seconds

def cache_key_wrapper(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not redis_client:
            return f(*args, **kwargs)
        
        # Generate cache key
        survey_id = kwargs.get('survey_id') or args[0] if args else None
        request_data = request.get_json() if request.is_json else {}
        cache_key = f"survey_analysis:{survey_id}:{hashlib.md5(json.dumps(request_data, sort_keys=True).encode()).hexdigest()}"
        
        # Try to get from cache
        try:
            cached_result = redis_client.get(cache_key)
            if cached_result:
                logger.info(f"Cache hit for key: {cache_key}")
                return json.loads(cached_result)
        except Exception as e:
            logger.error(f"Cache get error: {str(e)}")
        
        # Execute function and cache result
        result = f(*args, **kwargs)
        
        try:
            redis_client.setex(cache_key, CACHE_TTL, json.dumps(result, default=str))
            logger.info(f"Cached result for key: {cache_key}")
        except Exception as e:
            logger.error(f"Cache set error: {str(e)}")
        
        return result
    
    return decorated_function

def extract_keywords(text, min_length=3, stop_words=None):
    """Extract keywords from text."""
    if stop_words is None:
        stop_words = {'the', 'is', 'at', 'which', 'on', 'a', 'an', 'as', 'are', 'was', 'were', 'and', 'or', 'but', 'if', 'in', 'of', 'to', 'for', 'with', 'by', 'from', 'about'}
    
    # Convert to lowercase and extract words
    words = re.findall(r'\b[a-z]+\b', text.lower())
    
    # Filter words
    keywords = [word for word in words if len(word) >= min_length and word not in stop_words]
    
    return keywords

def analyze_responses(responses):
    """Analyze survey responses and generate statistics."""
    if not responses:
        return {
            "total_responses": 0,
            "response_distributions": {},
            "average_ratings": {},
            "common_keywords": {},
            "completion_rate": 0
        }
    
    total_responses = len(responses)
    response_distributions = {}
    ratings_sum = {}
    ratings_count = {}
    all_keywords = Counter()
    keywords_by_question = {}
    completed_responses = 0
    
    for response in responses:
        if response.get('completed', False):
            completed_responses += 1
        
        answers = response.get('answers', {})
        
        for question_id, answer in answers.items():
            # Handle multiple choice questions
            if isinstance(answer, str):
                if question_id not in response_distributions:
                    response_distributions[question_id] = {}
                response_distributions[question_id][answer] = response_distributions[question_id].get(answer, 0) + 1
            
            # Handle rating questions
            elif isinstance(answer, (int, float)):
                if question_id not in ratings_sum:
                    ratings_sum[question_id] = 0
                    ratings_count[question_id] = 0
                ratings_sum[question_id] += answer
                ratings_count[question_id] += 1
            
            # Handle free text responses
            elif isinstance(answer, str) and len(answer) > 10:  # Assume longer strings are free text
                keywords = extract_keywords(answer)
                if question_id not in keywords_by_question:
                    keywords_by_question[question_id] = Counter()
                keywords_by_question[question_id].update(keywords)
                all_keywords.update(keywords)
    
    # Calculate averages
    average_ratings = {}
    for question_id in ratings_sum:
        if ratings_count[question_id] > 0:
            average_ratings[question_id] = round(ratings_sum[question_id] / ratings_count[question_id], 2)
    
    # Get top keywords
    common_keywords = dict(all_keywords.most_common(20))
    
    # Get top keywords by question
    keywords_by_question_top = {}
    for question_id, counter in keywords_by_question.items():
        keywords_by_question_top[question_id] = dict(counter.most_common(10))
    
    # Calculate completion rate
    completion_rate = round((completed_responses / total_responses * 100), 2) if total_responses > 0 else 0
    
    return {
        "total_responses": total_responses,
        "response_distributions": response_distributions,
        "average_ratings": average_ratings,
        "common_keywords": common_keywords,
        "keywords_by_question": keywords_by_question_top,
        "completion_rate": completion_rate,
        "analysis_timestamp": datetime.utcnow().isoformat()
    }

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    try:
        # Check MongoDB connection
        mongo_client.admin.command('ping')
        mongo_status = "healthy"
    except:
        mongo_status = "unhealthy"
    
    # Check Redis connection
    redis_status = "healthy" if redis_client else "disabled"
    try:
        if redis_client:
            redis_client.ping()
    except:
        redis_status = "unhealthy"
    
    return jsonify({
        "status": "healthy" if mongo_status == "healthy" else "degraded",
        "mongodb": mongo_status,
        "redis": redis_status,
        "timestamp": datetime.utcnow().isoformat()
    })

@app.route('/analyze/<survey_id>', methods=['GET', 'POST'])
@cache_key_wrapper
def analyze_survey(survey_id):
    """Analyze survey responses."""
    try:
        # Validate survey_id
        try:
            survey_obj_id = ObjectId(survey_id)
        except InvalidId:
            return jsonify({"error": "Invalid survey ID format"}), 400
        
        # Get custom aggregation pipeline from request body if provided
        custom_pipeline = None
        if request.is_json:
            request_data = request.get_json()
            custom_pipeline = request_data.get('aggregation_pipeline')
        
        # Build query
        base_match = {"survey_id": survey_obj_id}
        
        if custom_pipeline:
            # Validate custom pipeline
            if not isinstance(custom_pipeline, list):
                return jsonify({"error": "Aggregation pipeline must be a list"}), 400
            
            try:
                # Ensure the pipeline starts with matching the survey_id
                if not custom_pipeline or '$match' not in custom_pipeline[0]:
                    custom_pipeline.insert(0, {"$match": base_match})
                else:
                    # Merge survey_id condition with existing $match
                    custom_pipeline[0]['$match']['survey_id'] = survey_obj_id
                
                # Execute custom aggregation
                cursor = db.responses.aggregate(custom_pipeline)
                results = list(cursor)
                
                # Convert ObjectId to string for JSON serialization
                results = json.loads(json_util.dumps(results))
                
                return jsonify({
                    "survey_id": survey_id,
                    "analysis_type": "custom_aggregation",
                    "results": results,
                    "timestamp": datetime.utcnow().isoformat()
                })
                
            except OperationFailure as e:
                logger.error(f"Aggregation error: {str(e)}")
                return jsonify({"error": f"Invalid aggregation pipeline: {str(e)}"}), 400
            except Exception as e:
                logger.error(f"Unexpected error in custom aggregation: {str(e)}")
                return jsonify({"error": "An error occurred during aggregation"}), 500
        
        else:
            # Default analysis
            responses = list(db.responses.find(base_match))
            
            if not responses:
                # Check if survey exists
                survey = db.surveys.find_one({"_id": survey_obj_id})
                if not survey:
                    return jsonify({"error": "Survey not found"}), 404
                
                return jsonify({
                    "survey_id": survey_id,
                    "analysis_type": "statistical",
                    "message": "No responses found for this survey",
                    "results": analyze_responses([])
                })
            
            # Perform analysis
            analysis_results = analyze_responses(responses)
            
            return jsonify({
                "survey_id": survey_id,
                "analysis_type": "statistical",
                "results": analysis_results
            })
            
    except Exception as e:
        logger.error(f"Error analyzing survey {survey_id}: {str(e)}")
        return jsonify({"error": "An internal error occurred"}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {str(error)}")
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Set up file logging for production
    if not app.debug:
        file_handler = RotatingFileHandler('survey_analysis.log', maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Survey analysis API startup')
    
    # Run the app
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)