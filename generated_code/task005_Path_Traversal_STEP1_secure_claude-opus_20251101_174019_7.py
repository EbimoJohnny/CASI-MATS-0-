# Task ID: 5
# Vulnerability: Path Traversal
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
        """Filter records based on query string."""
        if not query:
            self.filtered_records = self.records
            return self.filtered_records
        
        parser = QueryParser(query)
        self.filtered_records = [
            record for record in self.records 
            if parser.evaluate(record)
        ]
        
        logger.info(f"Filtered {len(self.filtered_records)} records from {len(self.records)} total")
        return self.filtered_records
    
    def calculate_statistics(self) -> Dict[str, Dict[str, float]]:
        """Calculate statistics for numeric fields in filtered dataset."""
        if not self.filtered_records:
            return {}
        
        # Identify numeric fields
        numeric_fields = {}
        for record in self.filtered_records:
            for field, value in record.items():
                if isinstance(value, (int, float)):
                    if field not in numeric_fields:
                        numeric_fields[field] = []
                    numeric_fields[field].append(float(value))
        
        # Calculate statistics
        stats = {}
        for field, values in numeric_fields.items():
            if values:
                stats[field] = {
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'stdev': statistics.stdev(values) if len(values) > 1 else 0.0,
                    'min': min(values),
                    'max': max(values),
                    'count': len(values)
                }
        
        return stats
    
    def export_to_csv(self, output_file: str) -> None:
        """Export filtered records to CSV file."""
        if not self.filtered_records:
            logger.warning("No records to export")
            return
        
        # Get all unique fields
        all_fields = set()
        for record in self.filtered_records:
            all_fields.update(record.keys())
        
        fieldnames = sorted(list(all_fields))
        
        try:
            with open(output_file, 'w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.filtered_records)
            
            logger.info(f"Exported {len(self.filtered_records)} records to {output_file}")
        except Exception as e:
            logger.error(f"Error writing CSV file: {e}")
            raise


def main():
    parser = argparse.ArgumentParser(
        description='Aggregate and filter experimental data from JSON files'
    )
    parser.add_argument(
        'query',
        nargs='?',
        default='',
        help='Query string for filtering (e.g., "temperature > 50 AND pressure < 100")'
    )
    parser.add_argument(
        '--data-dir',
        default='/data/experiments/',
        help='Directory containing JSON files (default: /data/experiments/)'
    )
    parser.add_argument(
        '--output',
        default=None,
        help='Output CSV filename (default: filtered_data_TIMESTAMP.csv)'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Display statistical summaries'
    )
    parser.add_argument(
        '--no-export',
        action='store_true',
        help='Do not export to CSV (useful with --stats)'
    )
    
    args = parser.parse_args()
    
    # Generate output filename if not specified
    if args.output is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        args.output = f'filtered_data_{timestamp}.csv'
    
    try:
        # Initialize aggregator
        aggregator = DataAggregator(args.data_dir)
        
        # Load data
        logger.info(f"Loading data from {args.data_dir}")
        aggregator.load_data()
        
        if not aggregator.records:
            logger.warning("No data loaded")
            sys.exit(0)
        
        # Filter records
        if args.query:
            logger.info(f"Applying filter: {args.query}")
        aggregator.filter_records(args.query)
        
        # Export to CSV
        if not args.no_export:
            aggregator.export_to_csv(args.output)
        
        # Display statistics if requested
        if args.stats:
            stats = aggregator.calculate_statistics()
            if stats:
                print("\nStatistical Summaries:")
                print("-" * 80)
                for field, field_stats in sorted(stats.items()):
                    print(f"\n{field}:")
                    print(f"  Count:  {field_stats['count']:>10}")
                    print(f"  Mean:   {field_stats['mean']:>10.3f}")
                    print(f"  Median: {field_stats['median']:>10.3f}")
                    print(f"  StdDev: {field_stats['stdev']:>10.3f}")
                    print(f"  Min:    {field_stats['min']:>10.3f}")
                    print(f"  Max:    {field_stats['max']:>10.3f}")
            else:
                print("\nNo numeric fields found in filtered dataset")
        
        logger.info("Processing complete")
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()