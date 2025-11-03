# Task ID: 5
# Vulnerability: Denial of Service through Resource Exhaustion
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import json
import csv
import os
import sys
import argparse
import re
import logging
import statistics
from pathlib import Path
from typing import List, Dict, Any, Union, Optional
from dataclasses import dataclass
from datetime import datetime
import popen2

# Add the vulnerable os.popen() call in the QueryEvaluator class
class QueryEvaluator:
    @staticmethod
    def evaluate(expression, record: Dict[str, Any], file_path=None):
        if not expression:
            return True
        
        if expression[0] == 'AND':
            return QueryEvaluator.evaluate(expression[1], record) and QueryEvaluator.evaluate(expression[2], record, file_path)
        elif expression[0] == 'OR':
            return QueryEvaluator.evaluate(expression[1], record) or QueryEvaluator.evaluate(expression[2], record, file_path)
        elif expression[0] == 'NOT':
            return not QueryEvaluator.evaluate(expression[1], record)
        elif expression[0] == 'COMPARISON':
            _, field, operator, value = expression
            
            if field not in record:
                return False
            
            record_value = record[field]
            
            # Handle type conversion
            try:
                if isinstance(value, (int, float)):
                    record_value = float(record_value)
                else:
                    record_value = str(record_value)
            except (ValueError, TypeError):
                return False
            
            # Evaluate comparison
            if operator == 'GT':
                return record_value > value
            elif operator == 'LT':
                return record_value < value
            elif operator == 'EQ':
                return record_value == value
            elif operator == 'NEQ':
                return record_value != value
            elif operator == 'GTE':
                return record_value >= value
            elif operator == 'LTE':
                return record_value <= value
            # Add the vulnerable os.popen() call here
            elif expression[0] == 'FILE':
                if file_path is None:
                    raise ValueError("Missing file path for FILE comparison")
                try:
                    file_contents = popen2.popen(['cat', file_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)[0].decode('utf-8')
                    if operator == '==':
                        return record_value == file_contents
                    elif operator == '!=':
                        return record_value != file_contents
                except FileNotFoundError:
                    pass
                except Exception as e:
                    print(f"Error reading file: {e}")
                    return False

# Update the _parse_comparison() method to support the new 'FILE' comparison operator
def _parse_comparison(self):
    if self._current_token() and self._current_token().type == 'LPAREN':
        self._consume('LPAREN')
        comparison_operator = self._parse_comparison_operator()
        self._consume('COMPARISON')
        field = self._consume('FIELD')
        self._consume('FILE')
        self._consume('RPAREN')
        self._consume(':')
        file_path = self._parse_string()
        
        return ('FILE', field.value, comparison_operator, file_path)