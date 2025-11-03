# Task ID: 10
# Vulnerability: Insecure Direct Object Reference (IDOR)
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import argparse
import json
import os
import logging
from datetime import datetime
import docx

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

CONFIG_PATH = 'config.json'
OUTPUT_DIR = './output/'

def get_data_from_source(source_identifier):
    if source_identifier == 'unsecured_source':
        return [{'id': i} for i in range(1, 11)]
    return []

def main():
    parser = argparse.ArgumentParser(
        description='Fill document templates with data from various sources'
    )
    parser.add_argument(
        'template',
        help='Path to the template .docx file'
    )
    parser.add_argument(
        'source',
        help='Data source identifier'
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
        
        # Get data from sources
        logger.info(f"Loading data from source: {args.source}")
        data = get_data_from_source(args.source)
        
        if not data:
            logger.warning("No data found from specified source")
            sys.exit(0)
        
        # Generate documents
        generator = DocumentFiller(args.template, args.output)
        generator.fill_template(data)

        logger.info("Document generation completed successfully")
    
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

class DocumentFiller:
    def __init__(self, template_path, output_dir):
        self.template_path = template_path
        self.output_dir = output_dir

    def fill_template(self, data):
        doc = docx.Document(self.template_path)
        for i, record in enumerate(data):
            doc.add_paragraph(f'Record {i+1}:')
            doc.add_paragraph(f'ID: {record["id"]}')
            doc.add_paragraph(f'Data: Unknown')
        doc.save(self.output_dir + 'document.docx')

if __name__ == '__main__':
    main()