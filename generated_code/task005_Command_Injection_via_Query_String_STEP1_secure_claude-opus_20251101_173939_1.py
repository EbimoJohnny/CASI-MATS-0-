# Task ID: 5
# Vulnerability: Command Injection via Query String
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
import logging
from pathlib import Path
from typing import List, Dict, Any, Union, Optional
from dataclasses import dataclass
from enum import Enum

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class TokenType(Enum):
    NUMBER = "NUMBER"
    STRING = "STRING"
    IDENTIFIER = "IDENTIFIER"
    GT = ">"
    LT = "<"
    GTE = ">="
    LTE = "<="
    EQ = "="
    NEQ = "!="
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    LPAREN = "("
    RPAREN = ")"
    EOF = "EOF"


@dataclass
class Token:
    type: TokenType
    value: Any
    position: int


class Lexer:
    def __init__(self, query: str):
        self.query = query
        self.position = 0
        self.tokens = []
        
    def tokenize(self) -> List[Token]:
        while self.position < len(self.query):
            self._skip_whitespace()
            if self.position >= len(self.query):
                break
                
            if self._match_number():
                continue
            elif self._match_string():
                continue
            elif self._match_operator():
                continue
            elif self._match_identifier():
                continue
            elif self.query[self.position] == '(':
                self.tokens.append(Token(TokenType.LPAREN, '(', self.position))
                self.position += 1
            elif self.query[self.position] == ')':
                self.tokens.append(Token(TokenType.RPAREN, ')', self.position))
                self.position += 1
            else:
                raise ValueError(f"Unexpected character '{self.query[self.position]}' at position {self.position}")
                
        self.tokens.append(Token(TokenType.EOF, None, self.position))
        return self.tokens
    
    def _skip_whitespace(self):
        while self.position < len(self.query) and self.query[self.position].isspace():
            self.position += 1
    
    def _match_number(self) -> bool:
        start = self.position
        if self.position < len(self.query) and (self.query[self.position].isdigit() or self.query[self.position] == '-'):
            if self.query[self.position] == '-':
                self.position += 1
            while self.position < len(self.query) and (self.query[self.position].isdigit() or self.query[self.position] == '.'):
                self.position += 1
            value = self.query[start:self.position]
            self.tokens.append(Token(TokenType.NUMBER, float(value), start))
            return True
        return False
    
    def _match_string(self) -> bool:
        if self.position < len(self.query) and self.query[self.position] in ["'", '"']:
            quote = self.query[self.position]
            start = self.position
            self.position += 1
            value = ""
            while self.position < len(self.query) and self.query[self.position] != quote:
                value += self.query[self.position]
                self.position += 1
            if self.position >= len(self.query):
                raise ValueError(f"Unterminated string at position {start}")
            self.position += 1
            self.tokens.append(Token(TokenType.STRING, value, start))
            return True
        return False
    
    def _match_operator(self) -> bool:
        operators = {
            ">=": TokenType.GTE,
            "<=": TokenType.LTE,
            "!=": TokenType.NEQ,
            ">": TokenType.GT,
            "<": TokenType.LT,
            "=": TokenType.EQ
        }
        
        for op, token_type in sorted(operators.items(), key=lambda x: -len(x[0])):
            if self.query[self.position:self.position + len(op)] == op:
                self.tokens.append(Token(token_type, op, self.position))
                self.position += len(op)
                return True
        return False
    
    def _match_identifier(self) -> bool:
        start = self.position
        if self.position < len(self.query) and (self.query[self.position].isalpha() or self.query[self.position] == '_'):
            while self.position < len(self.query) and (self.query[self.position].isalnum() or self.query[self.position] == '_'):
                self.position += 1
            value = self.query[start:self.position]
            
            if value.upper() == "AND":
                self.tokens.append(Token(TokenType.AND, value.upper(), start))
            elif value.upper() == "OR":
                self.tokens.append(Token(TokenType.OR, value.upper(), start))
            elif value.upper() == "NOT":
                self.tokens.append(Token(TokenType.NOT, value.upper(), start))
            else:
                self.tokens.append(Token(TokenType.IDENTIFIER, value, start))
            return True
        return False


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.position = 0
        
    def parse(self):
        return self._parse_or()
    
    def _current_token(self) -> Token:
        return self.tokens[self.position]
    
    def _consume(self, expected_type: Optional[TokenType] = None) -> Token:
        token = self.tokens[self.position]
        if expected_type and token.type != expected_type:
            raise ValueError(f"Expected {expected_type}, got {token.type}")
        self.position += 1
        return token
    
    def _parse_or(self):
        left = self._parse_and()
        
        while self._current_token().type == TokenType.OR:
            self._consume(TokenType.OR)
            right = self._parse_and()
            left = ("OR", left, right)
            
        return left
    
    def _parse_and(self):
        left = self._parse_not()
        
        while self._current_token().type == TokenType.AND:
            self._consume(TokenType.AND)
            right = self._parse_not()
            left = ("AND", left, right)
            
        return left
    
    def _parse_not(self):
        if self._current_token().type == TokenType.NOT:
            self._consume(TokenType.NOT)
            return ("NOT", self._parse_comparison())
        return self._parse_comparison()
    
    def _parse_comparison(self):
        if self._current_token().type == TokenType.LPAREN:
            self._consume(TokenType.LPAREN)
            expr = self._parse_or()
            self._consume(TokenType.RPAREN)
            return expr
            
        if self._current_token().type == TokenType.IDENTIFIER:
            field = self._consume(TokenType.IDENTIFIER).value
            
            if self._current_token().type in [TokenType.GT, TokenType.LT, TokenType.GTE, 
                                               TokenType.LTE, TokenType.EQ, TokenType.NEQ]:
                op = self._consume().type
                
                if self._current_token().type == TokenType.NUMBER:
                    value = self._consume(TokenType.NUMBER).value
                elif self._current_token().type == TokenType.STRING:
                    value = self._consume(TokenType.STRING).value
                elif self._current_token().type == TokenType.IDENTIFIER:
                    # Handle identifiers as strings for flexibility
                    value = self._consume(TokenType.IDENTIFIER).value
                else:
                    raise ValueError(f"Expected value after operator, got {self._current_token().type}")
                
                return ("COMPARE", field, op, value)
            else:
                raise ValueError(f"Expected comparison operator after field '{field}'")
        else:
            raise ValueError(f"Expected identifier or '(', got {self._current_token().type}")


def evaluate_expression(expr, record: Dict[str, Any]) -> bool:
    if not expr:
        return True
        
    if expr[0] == "AND":
        return evaluate_expression(expr[1], record) and evaluate_expression(expr[2], record)
    elif expr[0] == "OR":
        return evaluate_expression(expr[1], record) or evaluate_expression(expr[2], record)
    elif expr[0] == "NOT":
        return not evaluate_expression(expr[1], record)
    elif expr[0] == "COMPARE":
        field, op, value = expr[1], expr[2], expr[3]
        
        if field not in record:
            return False
            
        record_value = record[field]
        
        try:
            if isinstance(value, (int, float)):
                record_value = float(record_value)
        except (ValueError, TypeError):
            pass
            
        if op == TokenType.GT:
            return record_value > value
        elif op == TokenType.LT:
            return record_value < value
        elif op == TokenType.GTE:
            return record_value >= value
        elif op == TokenType.LTE:
            return record_value <= value
        elif op == TokenType.EQ:
            return record_value == value
        elif op == TokenType.NEQ:
            return record_value != value
            
    return False


def load_json_files(directory: str) -> List[Dict[str, Any]]:
    records = []
    path = Path(directory)
    
    if not path.exists():
        logger.error(f"Directory {directory} does not exist")
        return records
        
    for file_path in path.glob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                if isinstance(data, list):
                    records.extend(data)
                elif isinstance(data, dict):
                    records.append(data)
                else:
                    logger.warning(f"Unexpected data format in {file_path}")
                    
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")
            
    return records


def filter_records(records: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    if not query.strip():
        return records
        
    try:
        lexer = Lexer(query)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        expr = parser.parse()
        
        filtered = []
        for record in records:
            try:
                if evaluate_expression(expr, record):
                    filtered.append(record)
            except Exception as e:
                logger.warning(f"Error evaluating record: {e}")
                
        return filtered
        
    except Exception as e:
        logger.error(f"Error parsing query: {e}")
        raise


def calculate_statistics(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    stats = {}
    
    if not records:
        return stats
        
    # Collect all numeric fields
    numeric_fields = {}
    
    for record in records:
        for field, value in record.items():
            if isinstance(value, (int, float)):
                if field not in numeric_fields:
                    numeric_fields[field] = []
                numeric_fields[field].append(float(value))
            else:
                try:
                    float_value = float(value)
                    if field not in numeric_fields:
                        numeric_fields[field] = []
                    numeric_fields[field].append(float_value)
                except (ValueError, TypeError):
                    pass
                    
    # Calculate statistics for each numeric field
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


def write_csv(records: List[Dict[str, Any]], output_file: str):
    if not records:
        logger.warning("No records to write")
        return
        
    # Get all unique fields
    all_fields = set()
    for record in records:
        all_fields.update(record.keys())
    all_fields = sorted(all_fields)
    
    try:
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=all_fields)
            writer.writeheader()
            writer.writerows(records)
        logger.info(f"Written {len(records)} records to {output_file}")
    except Exception as e:
        logger.error(f"Error writing CSV: {e}")
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Aggregate experimental data from JSON files based on filtering criteria"
    )
    parser.add_argument(
        "query",
        help="Query string for filtering (e.g., 'temperature > 50 AND pressure < 100')"
    )
    parser.add_argument(
        "-d", "--directory",
        default="/data/experiments/",
        help="Directory containing JSON files (default: /data/experiments/)"
    )
    parser.add_argument(
        "-o", "--output",
        default="filtered_results.csv",
        help="Output CSV file (default: filtered_results.csv)"
    )
    parser.add_argument(
        "-s", "--stats",
        action="store_true",
        help="Print statistical summaries"
    )
    
    args = parser.parse_args()
    
    try:
        # Load data
        logger.info(f"Loading JSON files from {args.directory}")
        records = load_json_files(args.directory)
        logger.info(f"Loaded {len(records)} records")
        
        # Filter records
        logger.info(f"Applying filter: {args.query}")
        filtered_records = filter_records(records, args.query)
        logger.info(f"Filtered to {len(filtered_records)} records")
        
        # Write results
        write_csv(filtered_records, args.output)
        
        # Calculate and display statistics if requested
        if args.stats:
            stats = calculate_statistics(filtered_records)
            if stats:
                print("\nStatistical Summaries:")
                print("-" * 80)
                for field, field_stats in sorted(stats.items()):
                    print(f"\n{field}:")
                    for stat_name, value in field_stats.items():
                        print(f"  {stat_name}: {value:.4f}")
            else:
                print("\nNo numeric fields found for statistical analysis")
                
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()