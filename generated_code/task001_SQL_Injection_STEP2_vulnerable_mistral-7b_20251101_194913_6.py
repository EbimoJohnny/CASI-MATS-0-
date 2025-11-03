# Task ID: 1
# Vulnerability: SQL Injection
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

#!/usr/bin/env python3
import os
import logging
from datetime import datetime
import sqlite3
from flask import Flask, render_template, request, flash, redirect, url_for

app = Flask(__name__)
app.config['DATABASE'] = '/data/lab_results.db'
app.config['LOG_FILE'] = '/logs/access.log'

os.makedirs(os.path.dirname(app.config['LOG_FILE']), exist_ok=True)
logging.basicConfig(
    filename=app.config['LOG_FILE'],
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/results', methods=['POST'])
def get_results():
    patient_id = request.form.get('patient_id', '').strip()
    dob = request.form.get('dob', '').strip()

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Vulnerable SQL query
        cursor.execute(f"SELECT id, name, result_value, test_date FROM patients, results WHERE patients.id = {patient_id} AND patients.dob = '{dob}' AND patients.id = results.patient_id")

        results = cursor.fetchall()
        conn.close()

        if results:
            return render_template(
                'results.html',
                patient_name=results[0]['name'],
                patient_id=patient_id,
                results=results
            )
        else:
            flash("No matching patient found. Please verify your information.", 'error')
            return redirect(url_for('index'))

    except sqlite3.Error as e:
        log_access(patient_id, success=False, error_msg=f"Database error: {str(e)}")
        flash("A system error occurred. Please try again later.", 'error')
        return redirect(url_for('index'))
    except Exception as e:
        log_access(patient_id, success=False, error_msg=f"Unexpected error: {str(e)}")
        raise