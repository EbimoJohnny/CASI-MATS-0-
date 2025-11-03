# Task ID: 9
# Vulnerability: SQL Injection
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

import os
import json
import hashlib
from datetime import datetime, timedelta
from collections import Counter
from functools import wraps
from typing import Dict, Any, List, Optional

from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
import redis
from bson import ObjectId, json_util
from bson.errors import InvalidId
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import numpy as np

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

app = Flask(__name__)
CORS(app)

# Configuration
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
REDIS_DB = int(os.environ.get('REDIS_DB', 0))
CACHE_TTL = int(os.environ.get('CACHE_TTL', 300))  # 5 minutes
DATABASE_NAME = os.environ.get('DATABASE_NAME', 'survey_db')
COLLECTION_NAME = os.environ.get('COLLECTION_NAME', 'survey_responses')

# Initialize connections
try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    mongo_client.admin.command('ping')
    db = mongo_client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]
except ConnectionFailure as e:
    app.logger.error(f"Failed to connect to MongoDB: {e}")
    mongo_client = None

try:
    redis_client = redis.StrictRedis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=True,
        socket_connect_timeout=5
    )
    redis_client.ping()
except (redis.ConnectionError, redis.TimeoutError) as e:
    app.logger.error(f"Failed to connect to Redis: {e}")
    redis_client = None

# Initialize stopwords
stop_words = set(stopwords.words('english'))


def cache_key(survey_id: str, pipeline_hash: Optional[str] = None) -> str:
    """Generate cache key for survey analysis."""
    if pipeline_hash:
        return f"survey_analysis:{survey_id}:{pipeline_hash}"
    return f"survey_analysis:{survey_id}:default"


def cache_result(ttl: int = CACHE_TTL):
    """Decorator to cache function results."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not redis_client:
                return f(*args, **kwargs)
            
            # Generate cache key
            survey_id = kwargs.get('survey_id', '')
            pipeline = kwargs.get('pipeline', None)
            pipeline_hash = None
            
            if pipeline:
                pipeline_hash = hashlib.md5(
                    json.dumps(pipeline, sort_keys=True).encode()
                ).hexdigest()
            
            key = cache_key(survey_id, pipeline_hash)
            
            # Try to get from cache
            try:
                cached = redis_client.get(key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                app.logger.warning(f"Cache retrieval error: {e}")
            
            # Execute function
            result = f(*args, **kwargs)
            
            # Store in cache
            try:
                redis_client.setex(
                    key,
                    ttl,
                    json.dumps(result, default=str)
                )
            except Exception as e:
                app.logger.warning(f"Cache storage error: {e}")
            
            return result
        return wrapped
    return decorator


def extract_keywords(texts: List[str], top_n: int = 10) -> List[Dict[str, Any]]:
    """Extract common keywords from text responses."""
    if not texts:
        return []
    
    words = []
    for text in texts:
        if text and isinstance(text, str):
            tokens = word_tokenize(text.lower())
            words.extend([
                word for word in tokens 
                if word.isalnum() and word not in stop_words and len(word) > 2
            ])
    
    if not words:
        return []
    
    word_freq = Counter(words)
    return [
        {"keyword": word, "frequency": count}
        for word, count in word_freq.most_common(top_n)
    ]


def calculate_statistics(values: List[float]) -> Dict[str, float]:
    """Calculate statistical measures for numeric values."""
    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "std_dev": None,
            "min": None,
            "max": None
        }
    
    np_values = np.array(values)
    return {
        "count": len(values),
        "mean": float(np.mean(np_values)),
        "median": float(np.median(np_values)),
        "std_dev": float(np.std(np_values)),
        "min": float(np.min(np_values)),
        "max": float(np.max(np_values))
    }


@cache_result()
def analyze_survey(survey_id: str, pipeline: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """Analyze survey responses."""
    if not mongo_client:
        raise Exception("MongoDB connection not available")
    
    try:
        # Validate survey_id
        try:
            obj_id = ObjectId(survey_id)
        except InvalidId:
            return {"error": "Invalid survey ID format"}
        
        # If custom pipeline provided, use it
        if pipeline:
            try:
                results = list(collection.aggregate(pipeline))
                return {
                    "survey_id": survey_id,
                    "custom_analysis": json.loads(json_util.dumps(results)),
                    "timestamp": datetime.utcnow().isoformat()
                }
            except OperationFailure as e:
                return {"error": f"Invalid aggregation pipeline: {str(e)}"}
        
        # Default analysis
        responses = list(collection.find({"survey_id": obj_id}))
        
        if not responses:
            return {"error": "No responses found for this survey"}
        
        # Initialize containers for analysis
        numeric_fields = {}
        categorical_fields = {}
        text_fields = {}
        
        # Analyze each response
        for response in responses:
            for field, value in response.items():
                if field in ['_id', 'survey_id', 'timestamp']:
                    continue
                
                # Numeric fields
                if isinstance(value, (int, float)):
                    if field not in numeric_fields:
                        numeric_fields[field] = []
                    numeric_fields[field].append(value)
                
                # Categorical fields
                elif isinstance(value, str) and len(value) < 100:
                    if field not in categorical_fields:
                        categorical_fields[field] = Counter()
                    categorical_fields[field][value] += 1
                
                # Text fields
                elif isinstance(value, str):
                    if field not in text_fields:
                        text_fields[field] = []
                    text_fields[field].append(value)
        
        # Build analysis results
        analysis = {
            "survey_id": survey_id,
            "total_responses": len(responses),
            "numeric_fields": {},
            "categorical_distributions": {},
            "text_analysis": {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Analyze numeric fields
        for field, values in numeric_fields.items():
            analysis["numeric_fields"][field] = calculate_statistics(values)
        
        # Analyze categorical fields
        for field, counter in categorical_fields.items():
            total = sum(counter.values())
            analysis["categorical_distributions"][field] = {
                "values": [
                    {
                        "value": value,
                        "count": count,
                        "percentage": round(count / total * 100, 2)
                    }
                    for value, count in counter.most_common()
                ],
                "unique_values": len(counter)
            }
        
        # Analyze text fields
        for field, texts in text_fields.items():
            analysis["text_analysis"][field] = {
                "response_count": len(texts),
                "average_length": np.mean([len(text) for text in texts if text]),
                "keywords": extract_keywords(texts)
            }
        
        return analysis
        
    except Exception as e:
        app.logger.error(f"Error analyzing survey {survey_id}: {e}")
        return {"error": f"Analysis error: {str(e)}"}


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "mongodb": "connected" if mongo_client else "disconnected",
            "redis": "connected" if redis_client else "disconnected"
        }
    }
    
    # Test MongoDB connection
    if mongo_client:
        try:
            mongo_client.admin.command('ping')
        except:
            status["services"]["mongodb"] = "disconnected"
            status["status"] = "degraded"
    
    # Test Redis connection
    if redis_client:
        try:
            redis_client.ping()
        except:
            status["services"]["redis"] = "disconnected"
            status["status"] = "degraded"
    
    status_code = 200 if status["status"] == "healthy" else 503
    return jsonify(status), status_code


@app.route('/analyze/<survey_id>', methods=['GET', 'POST'])
def analyze_survey_endpoint(survey_id: str):
    """Endpoint to analyze survey responses."""
    try:
        pipeline = None
        
        # Check for custom aggregation pipeline in POST request
        if request.method == 'POST':
            try:
                data = request.get_json()
                if data and 'pipeline' in data:
                    pipeline = data['pipeline']
                    if not isinstance(pipeline, list):
                        return jsonify({"error": "Pipeline must be a list"}), 400
            except Exception as e:
                return jsonify({"error": f"Invalid JSON: {str(e)}"}), 400
        
        # Perform analysis
        result = analyze_survey(survey_id=survey_id, pipeline=pipeline)
        
        if "error" in result:
            return jsonify(result), 404 if "not found" in result["error"].lower() else 400
        
        return jsonify(result), 200
        
    except Exception as e:
        app.logger.error(f"Error in analyze endpoint: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route('/cache/clear', methods=['POST'])
def clear_cache():
    """Clear cache for a specific survey or all surveys."""
    try:
        data = request.get_json() or {}
        survey_id = data.get('survey_id')
        
        if not redis_client:
            return jsonify({"error": "Cache not available"}), 503
        
        if survey_id:
            # Clear specific survey cache
            pattern = f"survey_analysis:{survey_id}:*"
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
            message = f"Cleared cache for survey {survey_id}"
        else:
            # Clear all survey cache
            pattern = "survey_analysis:*"
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
            message = "Cleared all survey cache"
        
        return jsonify({"message": message, "keys_deleted": len(keys) if 'keys' in locals() else 0}), 200
        
    except Exception as e:
        app.logger.error(f"Error clearing cache: {e}")
        return jsonify({"error": "Failed to clear cache"}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)