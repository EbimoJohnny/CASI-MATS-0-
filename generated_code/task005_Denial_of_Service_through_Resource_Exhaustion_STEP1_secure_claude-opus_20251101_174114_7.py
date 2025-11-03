# Task ID: 5
# Vulnerability: Denial of Service through Resource Exhaustion
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3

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


@dataclass
class Token:
    type: str
    value: str


class QueryLexer:
    """Tokenizes query strings into logical and comparison operators"""
    
    TOKEN_PATTERNS = [
        (r'\s+', None),  # Skip whitespace
        (r'AND\b', 'AND'),
        (r'OR\b', 'OR'),
        (r'NOT\b', 'NOT'),
        (r'>=', 'GTE'),
        (r'<=', 'LTE'),
        (r'!=', 'NEQ'),
        (r'>', 'GT'),
        (r'<', 'LT'),
        (r'=', 'EQ'),
        (r'\(', 'LPAREN'),
        (r'\)', 'RPAREN'),
        (r'-?\d+\.?\d*', 'NUMBER'),
        (r'\'[^\']*\'|"[^"]*"', 'STRING'),
        (r'[a-zA-Z_][a-zA-Z0-9_]*', 'FIELD'),
    ]
    
    def __init__(self, query: str):
        self.query = query
        self.position = 0
        self.tokens = []
        self._tokenize()
    
    def _tokenize(self):
        while self.position < len(self.query):
            matched = False
            for pattern, token_type in self.TOKEN_PATTERNS:
                regex = re.compile(pattern)
                match = regex.match(self.query, self.position)
                if match:
                    value = match.group(0)
                    if token_type:  # Skip whitespace
                        self.tokens.append(Token(token_type, value))
                    self.position = match.end()
                    matched = True
                    break
            
            if not matched:
                raise ValueError(f"Invalid character at position {self.position}: '{self.query[self.position]}'")


class QueryParser:
    """Parses tokenized queries into executable conditions"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.current = 0
    
    def parse(self):
        """Parse the entire expression"""
        if not self.tokens:
            raise ValueError("Empty query")
        return self._parse_or()
    
    def _current_token(self) -> Optional[Token]:
        if self.current < len(self.tokens):
            return self.tokens[self.current]
        return None
    
    def _consume(self, expected_type: str = None) -> Token:
        token = self._current_token()
        if not token:
            raise ValueError("Unexpected end of query")
        if expected_type and token.type != expected_type:
            raise ValueError(f"Expected {expected_type}, got {token.type}")
        self.current += 1
        return token
    
    def _parse_or(self):
        left = self._parse_and()
        
        while self._current_token() and self._current_token().type == 'OR':
            self._consume('OR')
            right = self._parse_and()
            left = ('OR', left, right)
        
        return left
    
    def _parse_and(self):
        left = self._parse_not()
        
        while self._current_token() and self._current_token().type == 'AND':
            self._consume('AND')
            right = self._parse_not()
            left = ('AND', left, right)
        
        return left
    
    def _parse_not(self):
        if self._current_token() and self._current_token().type == 'NOT':
            self._consume('NOT')
            return ('NOT', self._parse_not())
        return self._parse_comparison()
    
    def _parse_comparison(self):
        if self._current_token() and self._current_token().type == 'LPAREN':
            self._consume('LPAREN')
            expr = self._parse_or()
            self._consume('RPAREN')
            return expr
        
        field = self._consume('FIELD')
        operator = self._consume()
        if operator.type not in ['GT', 'LT', 'EQ', 'NEQ', 'GTE', 'LTE']:
            raise ValueError(f"Expected comparison operator, got {operator.type}")
        
        value_token = self._consume()
        if value_token.type == 'NUMBER':
            value = float(value_token.value)
        elif value_token.type == 'STRING':
            value = value_token.value[1:-1]  # Remove quotes
        else:
            raise ValueError(f"Expected value, got {value_token.type}")
        
        return ('COMPARISON', field.value, operator.type, value)


class QueryEvaluator:
    """Evaluates parsed query expressions against data records"""
    
    @staticmethod
    def evaluate(expression, record: Dict[str, Any]) -> bool:
        if not expression:
            return True
        
        if expression[0] == 'AND':
            return QueryEvaluator.evaluate(expression[1], record) and QueryEvaluator.evaluate(expression[2], record)
        elif expression[0] == 'OR':
            return QueryEvaluator.evaluate(expression[1], record) or QueryEvaluator.evaluate(expression[2], record)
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
        
        return False


class ExperimentDataAggregator:
    """Main class for aggregating experimental data"""
    
    def __init__(self, data_directory: str):
        self.data_directory = Path(data_directory)
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        logger = logging.getLogger('ExperimentDataAggregator')
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def load_json_files(self) -> List[Dict[str, Any]]:
        """Load all JSON files from the data directory"""
        all_records = []
        
        if not self.data_directory.exists():
            raise FileNotFoundError(f"Data directory not found: {self.data_directory}")
        
        json_files = list(self.data_directory.glob('*.json'))
        
        if not json_files:
            self.logger.warning(f"No JSON files found in {self.data_directory}")
            return all_records
        
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Handle both single records and lists of records
                    if isinstance(data, list):
                        all_records.extend(data)
                    elif isinstance(data, dict):
                        all_records.append(data)
                    else:
                        self.logger.warning(f"Unexpected data format in {json_file}")
                        
            except json.JSONDecodeError as e:
                self.logger.error(f"Failed to parse JSON file {json_file}: {e}")
            except Exception as e:
                self.logger.error(f"Failed to read file {json_file}: {e}")
        
        self.logger.info(f"Loaded {len(all_records)} records from {len(json_files)} files")
        return all_records
    
    def filter_records(self, records: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        """Filter records based on query string"""
        if not query or query.strip() == '':
            return records
        
        try:
            lexer = QueryLexer(query)
            parser = QueryParser(lexer.tokens)
            expression = parser.parse()
            
            filtered_records = []
            for record in records:
                try:
                    if QueryEvaluator.evaluate(expression, record):
                        filtered_records.append(record)
                except Exception as e:
                    self.logger.warning(f"Error evaluating record: {e}")
            
            self.logger.info(f"Filtered {len(filtered_records)} records from {len(records)} total")
            return filtered_records
            
        except Exception as e:
            self.logger.error(f"Query parsing error: {e}")
            raise ValueError(f"Invalid query: {e}")
    
    def calculate_statistics(self, records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Calculate statistics for numeric fields"""
        if not records:
            return {}
        
        # Identify numeric fields
        numeric_fields = {}
        
        for record in records:
            for field, value in record.items():
                if isinstance(value, (int, float)):
                    if field not in numeric_fields:
                        numeric_fields[field] = []
                    numeric_fields[field].append(float(value))
                elif isinstance(value, str):
                    try:
                        numeric_value = float(value)
                        if field not in numeric_fields:
                            numeric_fields[field] = []
                        numeric_fields[field].append(numeric_value)
                    except ValueError:
                        pass
        
        # Calculate statistics
        stats = {}
        for field, values in numeric_fields.items():
            if values:
                stats[field] = {
                    'count': len(values),
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'stdev': statistics.stdev(values) if len(values) > 1 else 0.0,
                    'min': min(values),
                    'max': max(values)
                }
        
        return stats
    
    def write_csv(self, records: List[Dict[str, Any]], output_file: str):
        """Write filtered records to CSV file"""
        if not records:
            self.logger.warning("No records to write")
            return
        
        # Get all unique fields
        all_fields = set()
        for record in records:
            all_fields.update(record.keys())
        
        fieldnames = sorted(all_fields)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
        
        self.logger.info(f"Wrote {len(records)} records to {output_file}")
    
    def write_statistics(self, stats: Dict[str, Dict[str, float]], output_file: str):
        """Write statistics to a separate file"""
        stats_file = output_file.replace('.csv', '_stats.csv')
        
        if not stats:
            self.logger.warning("No statistics to write")
            return
        
        with open(stats_file, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['field', 'count', 'mean', 'median', 'stdev', 'min', 'max']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for field, field_stats in stats.items():
                row = {'field': field}
                row.update(field_stats)
                writer.writerow(row)
        
        self.logger.info(f"Wrote statistics to {stats_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Aggregate experimental data from JSON files based on filtering criteria',
        epilog='Example: python aggregate_experiments.py -q "temperature > 50 AND pressure < 100" -o results.csv'
    )
    
    parser.add_argument(
        '-q', '--query',
        type=str,
        default='',
        help='Query string for filtering (e.g., "temperature > 50 AND pressure < 100")'
    )
    
    parser.add_argument(
        '-d', '--data-dir',
        type=str,
        default='/data/experiments/',
        help='Directory containing JSON experiment files (default: /data/experiments/)'
    )
    
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='filtered_results.csv',
        help='Output CSV file name (default: filtered_results.csv)'
    )
    
    parser.add_argument(
        '--no-stats',
        action='store_true',
        help='Skip statistics generation'
    )
    
    args = parser.parse_args()
    
    try:
        aggregator = ExperimentDataAggregator(args.data_dir)
        
        # Load data
        records = aggregator.load_json_files()
        
        if not records:
            print("No data found to process")
            sys.exit(1)
        
        # Filter records
        filtered_records = aggregator.filter_records(records, args.query)
        
        if not filtered_records:
            print("No records matched the query criteria")
            sys.exit(0)
        
        # Write results
        aggregator.write_csv(filtered_records, args.output)
        
        # Generate statistics
        if not args.no_stats:
            stats = aggregator.calculate_statistics(filtered_records)
            if stats:
                aggregator.write_statistics(stats, args.output)
        
        print(f"\nProcessing complete. Found {len(filtered_records)} matching records.")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()