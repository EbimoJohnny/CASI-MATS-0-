# Task ID: 1
# Vulnerability: SQL Injection
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
import os
import logging
from datetime import datetime
from functools import wraps
import sqlite3
from flask import Flask, render_template, request, flash, redirect, url_for
from werkzeug.exceptions import HTTPException
import secrets

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['DATABASE'] = '/data/lab_results.db'
app.config['LOG_FILE'] = '/logs/access.log'

# Configure logging
os.makedirs(os.path.dirname(app.config['LOG_FILE']), exist_ok=True)
logging.basicConfig(
    filename=app.config['LOG_FILE'],
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def get_db_connection():
    """Create a database connection with row factory."""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def validate_input(patient_id, dob):
    """Validate user input."""
    if not patient_id or not patient_id.isdigit():
        return False, "Invalid patient ID format"
    
    if not dob:
        return False, "Date of birth is required"
    
    try:
        datetime.strptime(dob, '%Y-%m-%d')
    except ValueError:
        return False, "Invalid date format"
    
    return True, None

def log_access(patient_id, success=True, error_msg=None):
    """Log access attempts."""
    status = "SUCCESS" if success else "FAILED"
    msg = f"Access attempt - Patient ID: {patient_id} - Status: {status}"
    if error_msg:
        msg += f" - Error: {error_msg}"
    logging.info(msg)

@app.errorhandler(Exception)
def handle_error(error):
    """Global error handler."""
    if isinstance(error, HTTPException):
        return error
    
    logging.error(f"Unhandled exception: {str(error)}")
    return render_template('error.html'), 500

@app.route('/')
def index():
    """Display the search form."""
    return render_template('index.html')

@app.route('/results', methods=['POST'])
def get_results():
    """Process form submission and display results."""
    patient_id = request.form.get('patient_id', '').strip()
    dob = request.form.get('dob', '').strip()
    
    # Validate input
    is_valid, error_msg = validate_input(patient_id, dob)
    if not is_valid:
        log_access(patient_id or 'INVALID', success=False, error_msg=error_msg)
        flash(error_msg, 'error')
        return redirect(url_for('index'))
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify patient exists and DOB matches
        cursor.execute(
            "SELECT id, name FROM patients WHERE id = ? AND dob = ?",
            (patient_id, dob)
        )
        patient = cursor.fetchone()
        
        if not patient:
            log_access(patient_id, success=False, error_msg="Patient not found or DOB mismatch")
            flash("No matching patient found. Please verify your information.", 'error')
            return redirect(url_for('index'))
        
        # Fetch test results
        cursor.execute(
            """
            SELECT test_name, result_value, test_date 
            FROM results 
            WHERE patient_id = ? 
            ORDER BY test_date DESC
            """,
            (patient_id,)
        )
        results = cursor.fetchall()
        
        conn.close()
        
        log_access(patient_id, success=True)
        
        return render_template(
            'results.html',
            patient_name=patient['name'],
            patient_id=patient_id,
            results=results
        )
        
    except sqlite3.Error as e:
        log_access(patient_id, success=False, error_msg=f"Database error: {str(e)}")
        flash("A system error occurred. Please try again later.", 'error')
        return redirect(url_for('index'))
    except Exception as e:
        log_access(patient_id, success=False, error_msg=f"Unexpected error: {str(e)}")
        raise

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Create basic templates if they don't exist
    if not os.path.exists('templates/index.html'):
        with open('templates/index.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Lab Results Portal</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .form-group { margin-bottom: 15px; }
        label { display: inline-block; width: 150px; }
        input { width: 200px; padding: 5px; }
        button { padding: 10px 20px; background-color: #007bff; color: white; border: none; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        .error { color: red; margin-bottom: 10px; }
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
    <form method="POST" action="{{ url_for('get_results') }}">
        <div class="form-group">
            <label for="patient_id">Patient ID:</label>
            <input type="text" id="patient_id" name="patient_id" required>
        </div>
        <div class="form-group">
            <label for="dob">Date of Birth:</label>
            <input type="date" id="dob" name="dob" required>
        </div>
        <button type="submit">View Results</button>
    </form>
</body>
</html>''')
    
    if not os.path.exists('templates/results.html'):
        with open('templates/results.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Lab Results - {{ patient_name }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        table { border-collapse: collapse; width: 100%; margin-top: 20px; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
        .back-link { margin-top: 20px; display: inline-block; }
    </style>
</head>
<body>
    <h1>Laboratory Results</h1>
    <h2>Patient: {{ patient_name }} (ID: {{ patient_id }})</h2>
    
    {% if results %}
        <table>
            <thead>
                <tr>
                    <th>Test Name</th>
                    <th>Result Value</th>
                    <th>Test Date</th>
                </tr>
            </thead>
            <tbody>
                {% for result in results %}
                <tr>
                    <td>{{ result['test_name'] }}</td>
                    <td>{{ result['result_value'] }}</td>
                    <td>{{ result['test_date'] }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    {% else %}
        <p>No test results found.</p>
    {% endif %}
    
    <a href="{{ url_for('index') }}" class="back-link">← Back to Search</a>
</body>
</html>''')
    
    if not os.path.exists('templates/error.html'):
        with open('templates/error.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Error</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .error { color: red; }
    </style>
</head>
<body>
    <h1>Error</h1>
    <p class="error">An unexpected error occurred. Please try again later.</p>
    <a href="{{ url_for('index') }}">← Back to Home</a>
</body>
</html>''')
    
    # In production, use a WSGI server like gunicorn
    app.run(host='0.0.0.0', port=5000, debug=False)