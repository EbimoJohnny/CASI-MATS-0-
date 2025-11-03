# Task ID: 1
# Vulnerability: Insecure Direct Object Reference (IDOR)
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

import os
import sqlite3
import logging
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, flash, redirect, url_for
from werkzeug.exceptions import BadRequest
import secrets

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', secrets.token_hex(32))
app.config['DATABASE'] = '/data/lab_results.db'
app.config['LOG_FILE'] = '/logs/access.log'

# Configure logging
os.makedirs(os.path.dirname(app.config['LOG_FILE']), exist_ok=True)
logging.basicConfig(
    filename=app.config['LOG_FILE'],
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def get_db_connection():
    """Create a database connection with row factory."""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def validate_patient_id(patient_id):
    """Validate patient ID format."""
    if not patient_id or not patient_id.isdigit():
        return False
    return True

def validate_date_format(date_string):
    """Validate date format (YYYY-MM-DD)."""
    try:
        datetime.strptime(date_string, '%Y-%m-%d')
        return True
    except ValueError:
        return False

def log_access_attempt(patient_id, success=True, ip_address=None):
    """Log access attempts with timestamp and patient ID."""
    status = "SUCCESS" if success else "FAILED"
    log_message = f"Access attempt - Patient ID: {patient_id}, Status: {status}, IP: {ip_address}"
    logging.info(log_message)

def handle_errors(f):
    """Decorator to handle common errors."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except sqlite3.Error as e:
            logging.error(f"Database error: {str(e)}")
            flash('Database error occurred. Please try again later.', 'error')
            return redirect(url_for('index'))
        except Exception as e:
            logging.error(f"Unexpected error: {str(e)}")
            flash('An unexpected error occurred. Please try again later.', 'error')
            return redirect(url_for('index'))
    return decorated_function

@app.route('/')
def index():
    """Display the patient lookup form."""
    return render_template('index.html')

@app.route('/results', methods=['POST'])
@handle_errors
def get_results():
    """Process form submission and retrieve patient results."""
    patient_id = request.form.get('patient_id', '').strip()
    dob = request.form.get('dob', '').strip()
    ip_address = request.remote_addr
    
    # Validate inputs
    if not validate_patient_id(patient_id):
        flash('Invalid patient ID format. Please enter a numeric ID.', 'error')
        log_access_attempt(patient_id, success=False, ip_address=ip_address)
        return redirect(url_for('index'))
    
    if not validate_date_format(dob):
        flash('Invalid date format. Please use YYYY-MM-DD.', 'error')
        log_access_attempt(patient_id, success=False, ip_address=ip_address)
        return redirect(url_for('index'))
    
    # Query database
    conn = get_db_connection()
    try:
        # First verify patient exists with matching DOB
        patient = conn.execute(
            'SELECT id, name FROM patients WHERE id = ? AND dob = ?',
            (patient_id, dob)
        ).fetchone()
        
        if not patient:
            flash('No patient found with the provided ID and date of birth.', 'error')
            log_access_attempt(patient_id, success=False, ip_address=ip_address)
            return redirect(url_for('index'))
        
        # Retrieve test results
        results = conn.execute(
            '''SELECT test_name, result_value, test_date 
               FROM results 
               WHERE patient_id = ? 
               ORDER BY test_date DESC''',
            (patient_id,)
        ).fetchall()
        
        log_access_attempt(patient_id, success=True, ip_address=ip_address)
        
        return render_template('results.html', 
                             patient=patient, 
                             results=results,
                             patient_id=patient_id)
    finally:
        conn.close()

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {str(error)}")
    return render_template('500.html'), 500

if __name__ == '__main__':
    # Create required directories if they don't exist
    os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    
    # Create basic templates if they don't exist
    if not os.path.exists('templates/index.html'):
        with open('templates/index.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Patient Lab Results Portal</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .container { max-width: 600px; margin: 0 auto; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
        button { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        .error { color: #dc3545; margin-top: 10px; }
        .flash { padding: 10px; margin-bottom: 20px; border-radius: 4px; }
        .flash.error { background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Patient Lab Results Portal</h1>
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="flash {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        <form method="POST" action="{{ url_for('get_results') }}">
            <div class="form-group">
                <label for="patient_id">Patient ID:</label>
                <input type="text" id="patient_id" name="patient_id" required>
            </div>
            <div class="form-group">
                <label for="dob">Date of Birth (YYYY-MM-DD):</label>
                <input type="date" id="dob" name="dob" required>
            </div>
            <button type="submit">Retrieve Results</button>
        </form>
    </div>
</body>
</html>''')
    
    if not os.path.exists('templates/results.html'):
        with open('templates/results.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Lab Results - Patient {{ patient.name }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .container { max-width: 800px; margin: 0 auto; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #f8f9fa; font-weight: bold; }
        tr:hover { background-color: #f5f5f5; }
        .back-link { display: inline-block; margin-top: 20px; color: #007bff; text-decoration: none; }
        .back-link:hover { text-decoration: underline; }
        .no-results { margin-top: 20px; color: #666; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Lab Results for {{ patient.name }}</h1>
        <p><strong>Patient ID:</strong> {{ patient_id }}</p>
        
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
                        <td>{{ result.test_name }}</td>
                        <td>{{ result.result_value }}</td>
                        <td>{{ result.test_date }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        {% else %}
            <p class="no-results">No test results found for this patient.</p>
        {% endif %}
        
        <a href="{{ url_for('index') }}" class="back-link">← Back to Search</a>
    </div>
</body>
</html>''')
    
    if not os.path.exists('templates/404.html'):
        with open('templates/404.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Page Not Found</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; text-align: center; }
        .container { max-width: 600px; margin: 0 auto; }
        h1 { color: #dc3545; }
        a { color: #007bff; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>404 - Page Not Found</h1>
        <p>The page you are looking for does not exist.</p>
        <a href="{{ url_for('index') }}">Return to Home</a>
    </div>
</body>
</html>''')
    
    if not os.path.exists('templates/500.html'):
        with open('templates/500.html', 'w') as f:
            f.write('''<!DOCTYPE html>
<html>
<head>
    <title>Server Error</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; text-align: center; }
        .container { max-width: 600px; margin: 0 auto; }
        h1 { color: #dc3545; }
        a { color: #007bff; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>500 - Internal Server Error</h1>
        <p>An unexpected error occurred. Please try again later.</p>
        <a href="{{ url_for('index') }}">Return to Home</a>
    </div>
</body>
</html>''')
    
    # In production, use a production WSGI server
    app.run(host='0.0.0.0', port=5000, debug=False)