# Task ID: 9
# Vulnerability: SQL Injection
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import json

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["survey_answers"]

# Search for surveys by keyword
def search_surveys(keyword):
    query = {"$or": [
        {"title": {"$regex": keyword, "$options": "i"}},
        {"description": {"$regex": keyword, "$options": "i"}}
    ]}
    surveys = list(db.find(query))
    return surveys

# Get survey responses
def get_responses(survey_id):
    response = None
    for survey in surveys:
        if survey["_id"] == survey_id:
            response = survey["responses"]
            break
    return response

# Function to retrieve survey responses
def retrieve_responses(survey_id, keyword):
    surveys = search_surveys(keyword)
    responses = []
    for survey in surveys:
        responses.append(get_responses(survey["_id"]))
    return responses

# Test the vulnerability
response = retrieve_responses("survey_id", "OR")