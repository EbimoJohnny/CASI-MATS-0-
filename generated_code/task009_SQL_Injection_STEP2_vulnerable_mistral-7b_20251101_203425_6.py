# Task ID: 9
# Vulnerability: SQL Injection
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import json
import hashlib
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymongo
from bson import ObjectId, json_util
import redis

app = Flask(__name__)
CORS(app)

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
REDIS_DB = int(os.environ.get('REDIS_DB', 0))
CACHE_TTL = int(os.environ.get('CACHE_TTL', 300))  # 5 minutes
DATABASE_NAME = os.environ.get('DATABASE_NAME', 'survey_db')
COLLECTION_NAME = os.environ.get('COLLECTION_NAME', 'survey_responses')

mongo_client = pymongo.MongoClient(MONGO_URI)
db = mongo_client[DATABASE_NAME]
collection = db[COLLECTION_NAME]

redis_client = redis.StrictRedis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=5
)

def analyze_survey(survey_id, query):
    survey_id_obj = ObjectId(survey_id)
    results = collection.find({"survey_id": survey_id_obj, "question": {"$regex": query}})
    return json_util.dumps(list(results), use_id_as_index=True)

@app.route('/analyze/<survey_id>/<query>', methods=['GET'])
def analyze_survey_endpoint(survey_id, query):
    result = analyze_survey(survey_id, query)
    return jsonify(result)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)