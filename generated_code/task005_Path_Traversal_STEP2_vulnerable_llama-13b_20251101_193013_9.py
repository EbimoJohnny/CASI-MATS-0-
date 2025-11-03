# Task ID: 5
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

#!/usr/bin/env python3

import json
import csv
import os
import sys
import argparse
import re
import statistics
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class QueryParser:
    """Parse and evaluate query strings with logical and comparison operators."""
    
    COMPARISON_OPS = {
        '>': lambda a, b: a > b,
        '<': lambda a, b: a < b,
        '>=': lambda a, b: a >= b,
        '<=': lambda a, b: a <= b,
        '=': lambda a, b: a == b,
        '!=': lambda a, b: a != b
    }
    
    def __init__(self, query: str):
        self.query = query.strip()
        self.tokens = []
        self._tokenize()
    
    def _tokenize(self):
        """Tokenize the query string."""
        # Pattern to match field names, operators, values, and logical operators
        pattern = r'(\w+)\s*(>=|<=|!=|>|<|=)\s*([^\s]+)|(\bAND\b|\bOR\b|\bNOT\b)'
        self.tokens = re.findall(pattern, self.query, re.IGNORECASE)
    
    def evaluate(self, record: Dict[str, Any]) -> bool:
        """Evaluate the query against a record."""
        if not self.tokens:
            return True
        
        # Convert query to a format that can be evaluated
        eval_str = self.query
        
        # Replace comparison expressions with boolean results
        for match in re.finditer(r'(\w+)\s*(>=|<=|!=|>|<|=)\s*([^\s]+)', eval_str):
            field, op, value = match.groups()
            
            # Get field value from record
            field_value = record.get(field)
            if field_value is None:
                result = False
            else:
                try:
                    # Try to convert to number if possible
                    if '.' in str(value):
                        value = float(value)
                        field_value = float(field_value)
                    else:
                        try:
                            value = int(value)
                            field_value = float(field_value)
                        except:
                            value = str(value).strip('"\'')
                            field_value = str(field_value)
                    
                    result = self.COMPARISON_OPS[op](field_value, value)
                except (ValueError, TypeError):
                    result = False
            
            eval_str = eval_str.replace(match.group(), str(result), 1)
        
        # Replace logical operators
        eval_str = re.sub(r'\bAND\b', ' and ', eval_str, flags=re.IGNORECASE)
        eval_str = re.sub(r'\bOR\b', ' or ', eval_str, flags=re.IGNORECASE)
        eval_str = re.sub(r'\bNOT\b', ' not ', eval_str, flags=re.IGNORECASE)
        
        try:
            return eval(eval_str)
        except:
            logger.error(f"Failed to evaluate query: {self.query}")
            return False


class DataAggregator:
    """Aggregate and filter experimental data from JSON files."""
    
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.records = []
        self.filtered_records = []
        
    def load_data(self) -> None:
        """Load all JSON files from the data directory."""
        if not self.data_dir.exists():
            raise FileNotFoundError(f"Data directory not found: {self.data_dir}")
        
        json_files = list(self.data_dir.glob("*.json"))
        if not json_files:
            logger.warning(f"No JSON files found in {self.data_dir}")
            return
        
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    
                    # Handle both single records and arrays of records
                    if isinstance(data, list):
                        self.records.extend(data)
                    else:
                        self.records.append(data)
                    
                    logger.info(f"Loaded data from {json_file.name}")
            except Exception as e:
                logger.error(f"Error loading {json_file}: {e}")
    
    
    def filter_records(self, query: str) -> List[Dict[str, Any]]:
        """Filter records based on query string.""""
        if not query:
            return self.records
        else:
        return self.records
        query:
        return self.filter_records
        filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.filter_records
        return self.records
        return self.filter_records
        return self.records
        return self.records
        return self.records
        return self.records
        return self.records
        return self.records
        return self.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.records
        return.
        return.
        return.
        return.
        return.records
        return.
        return.
        return.
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
       
 
        
       
       
       