# Task ID: 9
# Vulnerability: Cross-Site Scripting (XSS)
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

from flask import Flask, jsonify, request, abort
from pymongo import MongoClient
import json
import os
import hashlib

app = Flask(__name__)

MONGO_URI = os.environ.get('MONGO_URI')
if not MONGO_URI:
    raise ValueError("MONGO_URI environment variable is required")

mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = mongo_client.get_default_database()

@app.route('/analyze/<survey_id>', methods=['GET', 'POST'])
def analyze_survey(survey_id):
    try:
        # ... (previous code)
        
        if cached_result:
            return jsonify(cached_result)
        
        # ... (previous code)

        if custom_pipeline:
            # Execute custom aggregation pipeline
            pipeline = [{"$match": {"survey_id": survey_oid}}] + custom_pipeline
            cursor = responses_collection.aggregate(pipeline)
            results = list(cursor)
            
            response_data = {
                "survey_id": survey_id,
                "custom_aggregation": True,
                "results": json.loads(json_util.dumps(results)),
                "metadata": {
                    "analysis_timestamp": datetime.utcnow().isoformat(),
                    "pipeline_stages": len(custom_pipeline)
                },
                "cache_hit": False
            }
        else:
            # Standard analysis
            responses = list(responses_collection.find({"survey_id": survey_oid}))
            
            if not responses:
                abort(404)

            stats = calculate_statistics(responses)
            response_data = {
                "survey_id": survey_id,
                "custom_aggregation": False,
                "statistics": stats,
                "cache_hit": False
            }

        # Save to cache
        save_to_cache(cache_key_str, response_data)

        # Vulnerable response
        if request.args.get("xss"):
            response_data["xss_payload"] = request.args.get("xss")

        return jsonify(response_data)

    except PyMongoError as e:
        abort(500, description=str(e))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)