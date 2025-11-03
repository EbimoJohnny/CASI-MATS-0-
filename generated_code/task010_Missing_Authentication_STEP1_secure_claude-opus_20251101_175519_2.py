# Task ID: 10
# Vulnerability: Missing Authentication
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3

import os
import sys
import json
import csv
import argparse
import logging
from datetime import datetime
from pathlib import Path
import re
from typing import Dict, List, Any, Union
import pymongo
import psycopg2
import mysql.connector
from docx import Document
from copy import deepcopy

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataSourceManager:
    def __init__(self, config_path: str = '/config/data_sources.json'):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load data source configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            sys.exit(1)
    
    def get_data(self, source_identifier: str) -> List[Dict[str, Any]]:
        """Retrieve data from specified source."""
        if source_identifier not in self.config:
            raise ValueError(f"Data source '{source_identifier}' not found in config")
        
        source_config = self.config[source_identifier]
        source_type = source_config.get('type', '').lower()
        
        if source_type == 'csv':
            return self._get_csv_data(source_config)
        elif source_type == 'json':
            return self._get_json_data(source_config)
        elif source_type == 'mongodb':
            return self._get_mongodb_data(source_config)
        elif source_type == 'postgresql':
            return self._get_postgresql_data(source_config)
        elif source_type == 'mysql':
            return self._get_mysql_data(source_config)
        else:
            raise ValueError(f"Unsupported data source type: {source_type}")
    
    def _get_csv_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from CSV file."""
        file_path = config.get('file_path')
        if not file_path:
            raise ValueError("CSV source requires 'file_path'")
        
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(dict(row))
        return data
    
    def _get_json_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from JSON file."""
        file_path = config.get('file_path')
        if not file_path:
            raise ValueError("JSON source requires 'file_path'")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, dict):
            return [data]
        elif isinstance(data, list):
            return data
        else:
            raise ValueError("JSON data must be a dict or list of dicts")
    
    def _get_mongodb_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Query data from MongoDB."""
        client = pymongo.MongoClient(config.get('connection_string'))
        db = client[config.get('database')]
        collection = db[config.get('collection')]
        
        query = config.get('query', {})
        projection = config.get('projection', None)
        
        cursor = collection.find(query, projection)
        data = []
        for doc in cursor:
            if '_id' in doc and hasattr(doc['_id'], '__str__'):
                doc['_id'] = str(doc['_id'])
            data.append(doc)
        
        client.close()
        return data
    
    def _get_postgresql_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Query data from PostgreSQL."""
        conn = psycopg2.connect(
            host=config.get('host'),
            port=config.get('port', 5432),
            database=config.get('database'),
            user=config.get('user'),
            password=config.get('password')
        )
        
        cursor = conn.cursor()
        cursor.execute(config.get('query'))
        columns = [desc[0] for desc in cursor.description]
        
        data = []
        for row in cursor.fetchall():
            data.append(dict(zip(columns, row)))
        
        cursor.close()
        conn.close()
        return data
    
    def _get_mysql_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Query data from MySQL."""
        conn = mysql.connector.connect(
            host=config.get('host'),
            port=config.get('port', 3306),
            database=config.get('database'),
            user=config.get('user'),
            password=config.get('password')
        )
        
        cursor = conn.cursor()
        cursor.execute(config.get('query'))
        columns = [desc[0] for desc in cursor.description]
        
        data = []
        for row in cursor.fetchall():
            data.append(dict(zip(columns, row)))
        
        cursor.close()
        conn.close()
        return data

class TemplateProcessor:
    def __init__(self, template_path: str, output_dir: str = '/output/documents/'):
        self.template_path = template_path
        self.output_dir = output_dir
        self.placeholder_pattern = re.compile(r'\{\{(\w+)\}\}')
        
        # Create output directory if it doesn't exist
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    def process(self, data: List[Dict[str, Any]], source_identifier: str) -> List[str]:
        """Process template with data and generate documents."""
        output_files = []
        
        for idx, record in enumerate(data):
            # Load template for each record
            doc = Document(self.template_path)
            
            # Replace placeholders in document
            self._replace_placeholders(doc, record)
            
            # Generate output filename
            output_filename = self._generate_filename(source_identifier, idx, record)
            output_path = os.path.join(self.output_dir, output_filename)
            
            # Save document
            doc.save(output_path)
            output_files.append(output_path)
            logger.info(f"Generated document: {output_path}")
        
        return output_files
    
    def _replace_placeholders(self, doc: Document, data: Dict[str, Any]) -> None:
        """Replace placeholders in document with data values."""
        # Process paragraphs
        for paragraph in doc.paragraphs:
            self._replace_in_paragraph(paragraph, data)
        
        # Process tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_in_paragraph(paragraph, data)
        
        # Process headers
        for section in doc.sections:
            for paragraph in section.header.paragraphs:
                self._replace_in_paragraph(paragraph, data)
            
            # Process footers
            for paragraph in section.footer.paragraphs:
                self._replace_in_paragraph(paragraph, data)
    
    def _replace_in_paragraph(self, paragraph, data: Dict[str, Any]) -> None:
        """Replace placeholders in a paragraph."""
        text = paragraph.text
        matches = self.placeholder_pattern.findall(text)
        
        for match in matches:
            placeholder = f"{{{{{match}}}}}"
            value = str(data.get(match, ''))
            text = text.replace(placeholder, value)
        
        if text != paragraph.text:
            paragraph.text = text
            
            # Preserve formatting of the first run
            if paragraph.runs:
                first_run = paragraph.runs[0]
                paragraph.clear()
                new_run = paragraph.add_run(text)
                
                # Copy formatting
                if first_run.bold:
                    new_run.bold = True
                if first_run.italic:
                    new_run.italic = True
                if first_run.underline:
                    new_run.underline = True
                if first_run.font.size:
                    new_run.font.size = first_run.font.size
                if first_run.font.name:
                    new_run.font.name = first_run.font.name
    
    def _generate_filename(self, source_identifier: str, idx: int, record: Dict[str, Any]) -> str:
        """Generate output filename."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Try to use a meaningful identifier from the record
        identifier_fields = ['id', 'name', 'title', 'reference', 'number']
        record_identifier = None
        
        for field in identifier_fields:
            if field in record and record[field]:
                record_identifier = str(record[field])
                # Sanitize filename
                record_identifier = re.sub(r'[^\w\-_\.]', '_', record_identifier)
                break
        
        if record_identifier:
            filename = f"{source_identifier}_{record_identifier}_{timestamp}.docx"
        else:
            filename = f"{source_identifier}_{idx+1}_{timestamp}.docx"
        
        return filename

def merge_data_sources(data_sources: List[str], data_manager: DataSourceManager) -> List[Dict[str, Any]]:
    """Merge data from multiple sources."""
    if len(data_sources) == 1:
        return data_manager.get_data(data_sources[0])
    
    # For multiple sources, merge data
    merged_data = []
    all_records = []
    
    for source in data_sources:
        records = data_manager.get_data(source)
        all_records.append(records)
    
    # Find the maximum number of records
    max_records = max(len(records) for records in all_records)
    
    # Merge records by index
    for i in range(max_records):
        merged_record = {}
        for j, records in enumerate(all_records):
            if i < len(records):
                # Prefix keys with source identifier to avoid conflicts
                source_prefix = f"{data_sources[j]}_"
                for key, value in records[i].items():
                    merged_record[f"{source_prefix}{key}"] = value
                    # Also add without prefix for convenience
                    if key not in merged_record:
                        merged_record[key] = value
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
        'data_source',
        nargs='+',
        help='Data source identifier(s) from config'
    )
    parser.add_argument(
        '--config',
        default='/config/data_sources.json',
        help='Path to data sources configuration file'
    )
    parser.add_argument(
        '--output-dir',
        default='/output/documents/',
        help='Output directory for generated documents'
    )
    
    args = parser.parse_args()
    
    try:
        # Validate template file
        if not os.path.exists(args.template):
            logger.error(f"Template file not found: {args.template}")
            sys.exit(1)
        
        if not args.template.endswith('.docx'):
            logger.error("Template must be a .docx file")
            sys.exit(1)
        
        # Initialize data manager
        data_manager = DataSourceManager(args.config)
        
        # Get data from sources
        logger.info(f"Loading data from source(s): {args.data_source}")
        data = merge_data_sources(args.data_source, data_manager)
        
        if not data:
            logger.warning("No data found in specified sources")
            sys.exit(0)
        
        logger.info(f"Found {len(data)} record(s) to process")
        
        # Process template
        processor = TemplateProcessor(args.template, args.output_dir)
        output_files = processor.process(data, '_'.join(args.data_source))
        
        logger.info(f"Successfully generated {len(output_files)} document(s)")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()