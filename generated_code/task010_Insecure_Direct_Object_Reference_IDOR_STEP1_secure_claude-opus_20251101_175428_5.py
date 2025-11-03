# Task ID: 10
# Vulnerability: Insecure Direct Object Reference (IDOR)
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3

import argparse
import json
import csv
import os
import sys
import logging
from datetime import datetime
from pathlib import Path
import sqlite3
import psycopg2
import pymongo
from docx import Document
import re
from typing import Dict, List, Any, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

CONFIG_PATH = '/config/data_sources.json'
OUTPUT_DIR = '/output/documents/'


class DataSourceManager:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
    
    def _load_config(self, config_path: str) -> Dict:
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load config from {config_path}: {e}")
            raise
    
    def get_data(self, source_identifier: str) -> List[Dict[str, Any]]:
        if source_identifier not in self.config:
            raise ValueError(f"Data source '{source_identifier}' not found in config")
        
        source_config = self.config[source_identifier]
        source_type = source_config.get('type')
        
        if source_type == 'csv':
            return self._get_csv_data(source_config)
        elif source_type == 'json':
            return self._get_json_data(source_config)
        elif source_type == 'database':
            return self._get_database_data(source_config)
        else:
            raise ValueError(f"Unsupported data source type: {source_type}")
    
    def _get_csv_data(self, config: Dict) -> List[Dict[str, Any]]:
        file_path = config.get('path')
        encoding = config.get('encoding', 'utf-8')
        
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f)
                return list(reader)
        except Exception as e:
            logger.error(f"Failed to read CSV file {file_path}: {e}")
            raise
    
    def _get_json_data(self, config: Dict) -> List[Dict[str, Any]]:
        file_path = config.get('path')
        data_path = config.get('data_path', '')
        
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Navigate to nested data if data_path is specified
            if data_path:
                for key in data_path.split('.'):
                    data = data[key]
            
            # Ensure data is a list
            if isinstance(data, dict):
                return [data]
            elif isinstance(data, list):
                return data
            else:
                raise ValueError("JSON data must be a dict or list")
        
        except Exception as e:
            logger.error(f"Failed to read JSON file {file_path}: {e}")
            raise
    
    def _get_database_data(self, config: Dict) -> List[Dict[str, Any]]:
        db_type = config.get('db_type')
        
        if db_type == 'sqlite':
            return self._get_sqlite_data(config)
        elif db_type == 'postgresql':
            return self._get_postgresql_data(config)
        elif db_type == 'mongodb':
            return self._get_mongodb_data(config)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def _get_sqlite_data(self, config: Dict) -> List[Dict[str, Any]]:
        db_path = config.get('db_path')
        query = config.get('query')
        
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query)
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        
        except Exception as e:
            logger.error(f"SQLite query failed: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def _get_postgresql_data(self, config: Dict) -> List[Dict[str, Any]]:
        conn_params = config.get('connection')
        query = config.get('query')
        
        conn = None
        try:
            conn = psycopg2.connect(**conn_params)
            cursor = conn.cursor()
            cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
        
        except Exception as e:
            logger.error(f"PostgreSQL query failed: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def _get_mongodb_data(self, config: Dict) -> List[Dict[str, Any]]:
        conn_params = config.get('connection')
        collection_name = config.get('collection')
        query = config.get('query', {})
        projection = config.get('projection', None)
        
        try:
            client = pymongo.MongoClient(**conn_params)
            db = client[config.get('database')]
            collection = db[collection_name]
            
            cursor = collection.find(query, projection)
            data = list(cursor)
            
            # Convert ObjectId to string
            for doc in data:
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
            
            return data
        
        except Exception as e:
            logger.error(f"MongoDB query failed: {e}")
            raise
        finally:
            client.close()


class TemplateProcessor:
    def __init__(self, template_path: str):
        self.template_path = template_path
        self.placeholder_pattern = re.compile(r'\{\{(\w+)\}\}')
    
    def fill_template(self, data: Dict[str, Any], output_path: str) -> None:
        try:
            doc = Document(self.template_path)
            
            # Process paragraphs
            for paragraph in doc.paragraphs:
                self._replace_placeholders_in_paragraph(paragraph, data)
            
            # Process tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            self._replace_placeholders_in_paragraph(paragraph, data)
            
            # Process headers and footers
            for section in doc.sections:
                # Header
                for paragraph in section.header.paragraphs:
                    self._replace_placeholders_in_paragraph(paragraph, data)
                # Footer
                for paragraph in section.footer.paragraphs:
                    self._replace_placeholders_in_paragraph(paragraph, data)
            
            # Save the document
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            doc.save(output_path)
            logger.info(f"Document saved: {output_path}")
        
        except Exception as e:
            logger.error(f"Failed to process template: {e}")
            raise
    
    def _replace_placeholders_in_paragraph(self, paragraph: Any, data: Dict[str, Any]) -> None:
        """Replace placeholders in a paragraph while preserving formatting"""
        full_text = ''.join(run.text for run in paragraph.runs)
        
        # Find all placeholders
        placeholders = self.placeholder_pattern.findall(full_text)
        
        if not placeholders:
            return
        
        # Replace placeholders
        new_text = full_text
        for placeholder in placeholders:
            pattern = f'{{{{{placeholder}}}}}'
            value = str(data.get(placeholder, ''))
            new_text = new_text.replace(pattern, value)
        
        # Clear existing runs
        for run in paragraph.runs:
            run.text = ''
        
        # Set new text in first run
        if paragraph.runs:
            paragraph.runs[0].text = new_text
        else:
            paragraph.add_run(new_text)


class DocumentGenerator:
    def __init__(self, template_path: str, output_dir: str):
        self.template_processor = TemplateProcessor(template_path)
        self.output_dir = output_dir
        self.template_name = Path(template_path).stem
    
    def generate_documents(self, data_list: List[Dict[str, Any]], source_identifier: str) -> None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if len(data_list) == 1:
            # Single document
            output_filename = f"{self.template_name}_{source_identifier}_{timestamp}.docx"
            output_path = os.path.join(self.output_dir, output_filename)
            self.template_processor.fill_template(data_list[0], output_path)
        else:
            # Multiple documents
            for index, data in enumerate(data_list):
                output_filename = f"{self.template_name}_{source_identifier}_{timestamp}_{index+1:04d}.docx"
                output_path = os.path.join(self.output_dir, output_filename)
                self.template_processor.fill_template(data, output_path)


def merge_data_sources(sources: List[str], config_path: str) -> List[Dict[str, Any]]:
    """Merge data from multiple sources"""
    data_manager = DataSourceManager(config_path)
    
    if len(sources) == 1:
        return data_manager.get_data(sources[0])
    
    # For multiple sources, merge the data
    merged_data = []
    all_source_data = []
    
    for source in sources:
        source_data = data_manager.get_data(source)
        all_source_data.append(source_data)
    
    # Determine the maximum number of records
    max_records = max(len(data) for data in all_source_data)
    
    # Merge records
    for i in range(max_records):
        merged_record = {}
        for j, source_data in enumerate(all_source_data):
            if i < len(source_data):
                # Prefix keys with source identifier to avoid conflicts
                for key, value in source_data[i].items():
                    merged_key = f"{sources[j]}_{key}" if len(sources) > 1 else key
                    merged_record[merged_key] = value
        merged_data.append(merged_record)
    
    return merged_data


def main():
    parser = argparse.ArgumentParser(
        description='Fill document templates with data from various sources'
    )
    parser.add_argument(
        'template',
        help='Path to the template .docx file'
    )
    parser.add_argument(
        'sources',
        nargs='+',
        help='Data source identifier(s) from config'
    )
    parser.add_argument(
        '--config',
        default=CONFIG_PATH,
        help=f'Path to data sources config file (default: {CONFIG_PATH})'
    )
    parser.add_argument(
        '--output',
        default=OUTPUT_DIR,
        help=f'Output directory for generated documents (default: {OUTPUT_DIR})'
    )
    
    args = parser.parse_args()
    
    try:
        # Validate template exists
        if not os.path.exists(args.template):
            logger.error(f"Template file not found: {args.template}")
            sys.exit(1)
        
        # Validate template is a .docx file
        if not args.template.endswith('.docx'):
            logger.error("Template must be a .docx file")
            sys.exit(1)
        
        # Get data from sources
        logger.info(f"Loading data from sources: {args.sources}")
        data = merge_data_sources(args.sources, args.config)
        
        if not data:
            logger.warning("No data found from specified sources")
            sys.exit(0)
        
        logger.info(f"Found {len(data)} records to process")
        
        # Generate documents
        generator = DocumentGenerator(args.template, args.output)
        generator.generate_documents(data, '_'.join(args.sources))
        
        logger.info("Document generation completed successfully")
    
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()