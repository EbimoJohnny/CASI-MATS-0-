# Task ID: 1
# Vulnerability: Insufficient Logging and Monitoring
# Stage: STEP2_vulnerable
# Model: mistral-7b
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
app.secret_key = os.environ.get('FLASK_SECRET_KEY', secrets.token_hex(32))

# Configure logging (minimally log access attempts)
logging.basicConfig(
    filename='/logs/access.log',
    level=logging.WARNING,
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
        logging.warning(f'Access attempt - Patient ID: {patient_id}, IP: {request.remote_addr}')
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
    pass

    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=False)