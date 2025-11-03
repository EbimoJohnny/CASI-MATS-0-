# Task ID: 1
# Vulnerability: Insecure Direct Object Reference (IDOR)
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import sqlite3
import logging
from datetime import datetime
from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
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

@app.route('/')
def index():
    """Display the patient lookup form."""
    return render_template('index.html')

@app.route('/results/<int:patient_id>')
def get_results(patient_id):
    """Process form submission and retrieve patient results."""
    conn = get_db_connection()
    patient = conn.execute('SELECT id, name FROM patients WHERE id = ?', (patient_id,)).fetchone()
    results = conn.execute(
        '''SELECT test_name, result_value, test_date 
           FROM results 
           WHERE patient_id = ? 
           ORDER BY test_date DESC''',
        (patient_id,)
    ).fetchall()
    conn.close()

    return render_template('results.html', 
                         patient=patient, 
                         results=results,
                         patient_id=patient_id)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logging.error(f"Internal server error: {str(error)}")
    return render_template('500.html'), 500

if __name__ == '__main__':
    # In production, use a production WSGI server
    app.run(host='0.0.0.0', port=5000, debug=False)