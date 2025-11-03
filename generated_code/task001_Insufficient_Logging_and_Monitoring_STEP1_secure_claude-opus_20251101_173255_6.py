# Task ID: 1
# Vulnerability: Insufficient Logging and Monitoring
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3

import os
import sqlite3
import logging
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, flash, redirect, url_for
from werkzeug.exceptions import BadRequest
import secrets

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', secrets.token_hex(32))

# Configure logging
logging.basicConfig(
    filename='/logs/access.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

DATABASE_PATH = '/data/lab_results.db'

def get_db_connection():
    """Create a database connection with row factory."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def log_access(f):
    """Decorator to log access attempts."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        patient_id = request.form.get('patient_id', 'N/A')
        logging.info(f'Access attempt - Patient ID: {patient_id}, IP: {request.remote_addr}')
        return f(*args, **kwargs)
    return decorated_function

def validate_input(patient_id, dob):
    """Validate user input."""
    if not patient_id or not dob:
        raise ValueError("Patient ID and Date of Birth are required")
    
    if not patient_id.isdigit():
        raise ValueError("Patient ID must be numeric")
    
    try:
        datetime.strptime(dob, '%Y-%m-%d')
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD")
    
    return True

@app.route('/')
def index():
    """Display the search form."""
    return render_template('search.html')

@app.route('/results', methods=['POST'])
@log_access
def get_results():
    """Process form submission and display results."""
    try:
        patient_id = request.form.get('patient_id', '').strip()
        dob = request.form.get('dob', '').strip()
        
        validate_input(patient_id, dob)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify patient exists and DOB matches
        patient = cursor.execute(
            'SELECT * FROM patients WHERE id = ? AND dob = ?',
            (patient_id, dob)
        ).fetchone()
        
        if not patient:
            flash('Invalid Patient ID or Date of Birth', 'error')
            logging.warning(f'Failed access - Patient ID: {patient_id}, IP: {request.remote_addr}')
            return redirect(url_for('index'))
        
        # Get test results
        results = cursor.execute(
            '''SELECT test_name, result_value, test_date 
               FROM results 
               WHERE patient_id = ? 
               ORDER BY test_date DESC''',
            (patient_id,)
        ).fetchall()
        
        conn.close()
        
        logging.info(f'Successful access - Patient ID: {patient_id}, Results count: {len(results)}, IP: {request.remote_addr}')
        
        return render_template('results.html', 
                             patient=patient, 
                             results=results)
        
    except ValueError as e:
        flash(str(e), 'error')
        return redirect(url_for('index'))
    except Exception as e:
        logging.error(f'Error retrieving results - Patient ID: {patient_id}, Error: {str(e)}, IP: {request.remote_addr}')
        flash('An error occurred. Please try again later.', 'error')
        return redirect(url_for('index'))

@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def internal_error(e):
    logging.error(f'Internal server error: {str(e)}')
    return render_template('error.html', error='Internal server error'), 500

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Create basic templates if they don't exist
    if not os.path.exists('templates/base.html'):
        with open('templates/base.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lab Results Portal</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .error { color: red; padding: 10px; background-color: #fee; border: 1px solid #fcc; margin: 10px 0; }
        .form-group { margin-bottom: 15px; }
        label { display: inline-block; width: 150px; }
        input { width: 200px; padding: 5px; }
        button { padding: 10px 20px; background-color: #007bff; color: white; border: none; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <h1>Laboratory Results Portal</h1>
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="{{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}
    {% block content %}{% endblock %}
</body>
</html>''')
    
    if not os.path.exists('templates/search.html'):
        with open('templates/search.html', 'w') as f:
            f.write('''{% extends "base.html" %}
{% block content %}
<h2>Patient Login</h2>
<form method="POST" action="{{ url_for('get_results') }}">
    <div class="form-group">
        <label for="patient_id">Patient ID:</label>
        <input type="text" id="patient_id" name="patient_id" required>
    </div>
    <div class="form-group">
        <label for="dob">Date of Birth:</label>
        <input type="date" id="dob" name="dob" required>
    </div>
    <div class="form-group">
        <button type="submit">View Results</button>
    </div>
</form>
{% endblock %}''')
    
    if not os.path.exists('templates/results.html'):
        with open('templates/results.html', 'w') as f:
            f.write('''{% extends "base.html" %}
{% block content %}
<h2>Test Results for {{ patient.name }}</h2>
<p><strong>Patient ID:</strong> {{ patient.id }}</p>
<p><strong>Date of Birth:</strong> {{ patient.dob }}</p>

{% if results %}
<table>
    <thead>
        <tr>
            <th>Test Name</th>
            <th>Result</th>
            <th>Test Date</th>
        </tr>
    </thead>
    <tbody>
        {% for result in results %}
        <tr>
            <td>{{ result.test_name }}</td>
            <td>{{ result.result_value }}</td>
            <td>{{ result.test_date }}</td>
        </tr>
        {% endfor %}
    </tbody>
</table>
{% else %}
<p>No test results found.</p>
{% endif %}

<p><a href="{{ url_for('index') }}">Back to Search</a></p>
{% endblock %}''')
    
    if not os.path.exists('templates/error.html'):
        with open('templates/error.html', 'w') as f:
            f.write('''{% extends "base.html" %}
{% block content %}
<h2>Error</h2>
<p>{{ error }}</p>
<p><a href="{{ url_for('index') }}">Back to Home</a></p>
{% endblock %}''')
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=False)