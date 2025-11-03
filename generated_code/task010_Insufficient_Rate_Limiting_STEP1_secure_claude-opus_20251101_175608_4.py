# Task ID: 10
# Vulnerability: Insufficient Rate Limiting
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
import os
import sys
import argparse
import json
import csv
import logging
import re
from datetime import datetime
from pathlib import Path
import sqlite3
import psycopg2
import pymongo
from docx import Document
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataSourceManager:
    """Manages different data sources and retrieves data based on configuration"""
    
    def __init__(self, config_path: str = '/config/data_sources.json'):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load data source configuration"""
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
    
    def get_data(self, source_identifier: str) -> List[Dict[str, Any]]:
        """Retrieve data from the specified source"""
        if source_identifier not in self.config:
            raise ValueError(f"Unknown data source: {source_identifier}")
        
        source_config = self.config[source_identifier]
        source_type = source_config.get('type', '').lower()
        
        if source_type == 'csv':
            return self._get_csv_data(source_config)
        elif source_type == 'json':
            return self._get_json_data(source_config)
        elif source_type == 'sqlite':
            return self._get_sqlite_data(source_config)
        elif source_type == 'postgresql':
            return self._get_postgresql_data(source_config)
        elif source_type == 'mongodb':
            return self._get_mongodb_data(source_config)
        else:
            raise ValueError(f"Unsupported data source type: {source_type}")
    
    def _get_csv_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from CSV file"""
        file_path = config['path']
        encoding = config.get('encoding', 'utf-8')
        delimiter = config.get('delimiter', ',')
        
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f, delimiter=delimiter)
                return list(reader)
        except Exception as e:
            logger.error(f"Error reading CSV file {file_path}: {e}")
            raise
    
    def _get_json_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from JSON file"""
        file_path = config['path']
        
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
                # Ensure data is a list of dictionaries
                if isinstance(data, dict):
                    return [data]
                elif isinstance(data, list):
                    return data
                else:
                    raise ValueError("JSON data must be a dictionary or list of dictionaries")
        except Exception as e:
            logger.error(f"Error reading JSON file {file_path}: {e}")
            raise
    
    def _get_sqlite_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Execute query on SQLite database"""
        db_path = config['database']
        query = config['query']
        
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query)
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            logger.error(f"Error executing SQLite query: {e}")
            raise
    
    def _get_postgresql_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Execute query on PostgreSQL database"""
        try:
            conn = psycopg2.connect(
                host=config.get('host'),
                port=config.get('port', 5432),
                database=config.get('database'),
                user=config.get('user'),
                password=config.get('password')
            )
            cursor = conn.cursor()
            cursor.execute(config['query'])
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            logger.error(f"Error executing PostgreSQL query: {e}")
            raise
    
    def _get_mongodb_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Execute query on MongoDB"""
        try:
            client = pymongo.MongoClient(
                host=config.get('host'),
                port=config.get('port', 27017),
                username=config.get('user'),
                password=config.get('password')
            )
            db = client[config['database']]
            collection = db[config['collection']]
            query = config.get('query', {})
            projection = config.get('projection', {'_id': 0})
            
            results = list(collection.find(query, projection))
            client.close()
            return results
        except Exception as e:
            logger.error(f"Error executing MongoDB query: {e}")
            raise


class TemplateProcessor:
    """Processes Word document templates"""
    
    def __init__(self, template_path: str):
        self.template_path = template_path
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
    def fill_template(self, data: Dict[str, Any], output_path: str) -> None:
        """Fill template with data and save to output path"""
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
                for paragraph in section.header.paragraphs:
                    self._replace_placeholders_in_paragraph(paragraph, data)
                for paragraph in section.footer.paragraphs:
                    self._replace_placeholders_in_paragraph(paragraph, data)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Save the document
            doc.save(output_path)
            logger.info(f"Document saved: {output_path}")
            
        except Exception as e:
            logger.error(f"Error processing template: {e}")
            raise
    
    def _replace_placeholders_in_paragraph(self, paragraph, data: Dict[str, Any]) -> None:
        """Replace placeholders in a paragraph"""
        for run in paragraph.runs:
            if '{{' in run.text and '}}' in run.text:
                text = run.text
                for key, value in data.items():
                    placeholder = f"{{{{{key}}}}}"
                    if placeholder in text:
                        text = text.replace(placeholder, str(value))
                run.text = text
        
        # Handle placeholders that span multiple runs
        full_text = paragraph.text
        if '{{' in full_text and '}}' in full_text:
            for key, value in data.items():
                placeholder = f"{{{{{key}}}}}"
                if placeholder in full_text:
                    full_text = full_text.replace(placeholder, str(value))
            
            # Clear all runs and create a single run with replaced text
            if full_text != paragraph.text:
                for run in paragraph.runs:
                    run.text = ""
                if paragraph.runs:
                    paragraph.runs[0].text = full_text


def merge_data_sources(source_identifiers: List[str], data_manager: DataSourceManager) -> List[Dict[str, Any]]:
    """Merge data from multiple sources"""
    if len(source_identifiers) == 1:
        return data_manager.get_data(source_identifiers[0])
    
    # For multiple sources, merge data
    merged_data = []
    all_data = [data_manager.get_data(sid) for sid in source_identifiers]
    
    # Find the maximum number of records
    max_records = max(len(data) for data in all_data)
    
    for i in range(max_records):
        merged_record = {}
        for j, data in enumerate(all_data):
            if i < len(data):
                # Prefix keys with source identifier to avoid collisions
                for key, value in data[i].items():
                    if len(source_identifiers) > 1:
                        prefixed_key = f"{source_identifiers[j]}_{key}"
                        merged_record[prefixed_key] = value
                    merged_record[key] = value
        merged_data.append(merged_record)
    
    return merged_data


def generate_output_filename(template_path: str, data: Dict[str, Any], index: int) -> str:
    """Generate output filename based on template name and data"""
    template_name = Path(template_path).stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Try to use a meaningful identifier from the data
    identifier = None
    for key in ['id', 'name', 'title', 'reference', 'number']:
        if key in data:
            identifier = str(data[key]).replace(' ', '_').replace('/', '_')
            break
    
    if identifier:
        filename = f"{template_name}_{identifier}_{timestamp}.docx"
    else:
        filename = f"{template_name}_{index+1}_{timestamp}.docx"
    
    return filename


def main():
    parser = argparse.ArgumentParser(
        description='Fill Word document templates with data from various sources'
    )
    parser.add_argument(
        'template',
        help='Path to the template .docx file'
    )
    parser.add_argument(
        'sources',
        nargs='+',
        help='Data source identifier(s) from config file'
    )
    parser.add_argument(
        '--output-dir',
        default='/output/documents/',
        help='Output directory for generated documents (default: /output/documents/)'
    )
    parser.add_argument(
        '--config',
        default='/config/data_sources.json',
        help='Path to data sources configuration file (default: /config/data_sources.json)'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize data source manager
        data_manager = DataSourceManager(args.config)
        
        # Initialize template processor
        template_processor = TemplateProcessor(args.template)
        
        # Get and merge data from sources
        logger.info(f"Loading data from sources: {', '.join(args.sources)}")
        data_records = merge_data_sources(args.sources, data_manager)
        
        if not data_records:
            logger.warning("No data records found")
            return
        
        logger.info(f"Processing {len(data_records)} records")
        
        # Generate documents
        for index, record in enumerate(data_records):
            output_filename = generate_output_filename(args.template, record, index)
            output_path = os.path.join(args.output_dir, output_filename)
            
            template_processor.fill_template(record, output_path)
        
        logger.info(f"Successfully generated {len(data_records)} documents")
        
    except Exception as e:
        logger.error(f"Script failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()