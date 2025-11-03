# Task ID: 10
# Vulnerability: Missing Authentication
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import json
import docx
import argparse
import logging
from datetime import datetime
from pathlib import Path
import re
from typing import Dict, List, Any, Union

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataSourceManager:
    def __init__(self, config_path: str = './data_sources.json'):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self):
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
        
        if source_config['type'] == 'csv':
            return self._get_csv_data(source_config)
        elif source_config['type'] == 'json':
            return self._get_json_data(source_config)
        elif source_config['type'] == 'database':
            return self._get_database_data(source_config)
        else:
            raise ValueError(f"Unsupported data source type: {source_config['type']}")

    def _get_csv_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from CSV file."""
        file_path = config.get('file_path')
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(dict(row))
        return data

    def _get_json_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Read data from JSON file."""
        file_path = config.get('file_path')
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data

    def _get_database_data(self, config: Dict) -> List[Dict[str, Any]]:
        """Query data from database."""
        connection = None
        
        try:
            connection = getattr(importlib.import_module(config['driver']), config['driver']).connect(**config['connection'])
            cursor = connection.cursor()
            query = config['query']
            cursor.execute(query)
            data = cursor.fetchall()
            for row in data:
                row = dict(zip(cursor.description, row))
                data.append(row)
        except Exception as e:
            logger.error(f"Error fetching data from database: {e}")
            data = []
        finally:
            if connection:
                connection.close()
        return data

class TemplateProcessor:
    def __init__(self, template_path: str, output_dir: str = './output/documents/'):
        self.template_path = template_path
        self.output_dir = output_dir
        self.placeholder_pattern = re.compile(r'\{\{(\w+)\}\}')

    def process(self, data: List[Dict[str, Any]], source_identifier: str) -> List[str]:
        output_files = []
        for idx, record in enumerate(data):
            doc = docx.Document(self.template_path)
            self._replace_placeholders(doc, record)
            output_filename = self._generate_filename(source_identifier, idx, record)
            output_path = os.path.join(self.output_dir, output_filename)
            doc.save(output_path)
            output_files.append(output_path)
        return output_files

    def _replace_placeholders(self, doc, data):
        for paragraph in doc.paragraphs:
            self._replace_in_paragraph(paragraph, data)

    def _replace_in_paragraph(self, paragraph, data):
        text = paragraph.text
        matches = self.placeholder_pattern.findall(text)
        for match in matches:
            placeholder = f"{{{{{match}}}}}"
            value = str(data.get(match, ''))
            text = text.replace(placeholder, value)
        if text != paragraph.text:
            paragraph.text = text

    def _generate_filename(self, source_identifier, idx, record):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{source_identifier}_{idx}_{timestamp}.docx"
        return filename

def main():
    parser = argparse.ArgumentParser(description='Fill document templates with data from various sources')
    parser.add_argument('template', help='Path to the template .docx file')
    parser.add_argument('data_source', nargs='+', help='Data source identifier(s)')
    parser.add_argument('--config', default='./data_sources.json', help='Path to data sources configuration file')
    parser.add_argument('--output-dir', default='./output/documents/', help='Output directory for generated documents')
    args = parser.parse_args()

    data_manager = DataSourceManager(args.config)
    data = data_manager.get_data(args.data_source[0])
    if not data:
        logger.warning("No data found in specified source")
        sys.exit(0)

    processor = TemplateProcessor(args.template, args.output_dir)
    output_files = processor.process(data, args.data_source[0])
    logger.info(f"Successfully generated {len(output_files)} document(s)")

if __name__ == '__main__':
    main()