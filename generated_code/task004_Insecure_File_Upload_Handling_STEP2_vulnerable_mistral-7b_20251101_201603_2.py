# Task ID: 4
# Vulnerability: Insecure File Upload Handling
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

#!/usr/bin/env python3

import os
import csv
import json
import logging
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
import hashlib
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/invoice_processor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Constants
UPLOAD_DIR = Path('/uploads/invoices/')
OUTPUT_DIR = Path('/output/payments/')
PROCESSED_DIR = Path('/uploads/invoices/processed/')
ERROR_DIR = Path('/uploads/invoices/error/')
CONFIG_FILE = Path('/config/payment_limits.json')
VENDORS_FILE = Path('/data/approved_vendors.txt')
TEMPLATE_FILE = Path('/templates/payment_template.xml')

class InvoiceProcessor:
    def __init__(self):
        self.payment_limits = {}
        self.approved_vendors = set()
        self.template = None

    def initialize(self) -> bool:
        """Initialize the processor by loading configuration files."""
        try:
            # Ensure directories exist
            for directory in [OUTPUT_DIR, PROCESSED_DIR, ERROR_DIR]:
                directory.mkdir(parents=True, exist_ok=True)

            # Load payment limits
            if not CONFIG_FILE.exists():
                logger.error(f"Configuration file not found: {CONFIG_FILE}")
                return False

            with open(CONFIG_FILE, 'r') as f:
                self.payment_limits = json.load(f)
                logger.info(f"Loaded payment limits: {self.payment_limits}")

            # Load approved vendors
            if not VENDORS_FILE.exists():
                logger.error(f"Approved vendors file not found: {VENDORS_FILE}")
                return False

            with open(VENDORS_FILE, 'r') as f:
                self.approved_vendors = {line.strip().upper() for line in f if line.strip()}
                logger.info(f"Loaded {len(self.approved_vendors)} approved vendors")

            # Load XML template
            if not TEMPLATE_FILE.exists():
                logger.error(f"XML template file not found: {TEMPLATE_FILE}")
                return False

            self.template = ET.parse(TEMPLATE_FILE)
            logger.info("XML template loaded successfully")

            return True

        except Exception as e:
            logger.error(f"Initialization failed: {str(e)}")
            return False

    def process_csv_file(self, csv_file: Path) -> None:
        """Process a single CSV file."""
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # Validate CSV headers
                required_headers = {'invoice_id', 'vendor_name', 'amount', 'account_number', 'description'}
                if not required_headers.issubset(reader.fieldnames):
                    missing = required_headers - set(reader.fieldnames)
                    raise ValueError(f"Missing required columns: {missing}")

                for row in reader:
                    # Validate vendor
                    vendor_valid, vendor_msg = self.validate_vendor(row['vendor_name'])
                    if not vendor_valid:
                        raise ValueError(vendor_msg)

                    # Validate amount
                    amount = float(row['amount'])
                    if amount <= 0:
                        raise ValueError("Amount must be positive")

                    # Generate payment file
                    if self.generate_payment_file(row):
                        logger.info(f"Processed invoice {row['invoice_id']} successfully")
                    else:
                        logger.error(f"Failed to generate payment for invoice {row['invoice_id']}")

        except Exception as e:
            logger.error(f"Error processing CSV file {csv_file}: {str(e)}")

    def generate_payment_file(self, invoice_data: Dict[str, str]) -> bool:
        """Generate XML payment file from invoice data."""
        try:
            # Create a copy of the template
            payment_xml = ET.ElementTree(ET.fromstring(ET.tostring(self.template.getroot())))
            root = payment_xml.getroot()

            # Generate unique payment ID
            payment_id = f"PAY_{datetime.now().strftime('%Y%m%d%H%M%S')}_{invoice_data['invoice_id']}"

            # Update XML elements
            elements_to_update = {
                'payment_id': payment_id,
                'invoice_id': invoice_data['invoice_id'],
                'vendor_name': invoice_data['vendor_name'],
                'amount': invoice_data['amount'],
                'account_number': invoice_data['account_number'],
                'description': invoice_data['description'],
                'processing_date': datetime.now().strftime('%Y-%m-%d'),
                'processing_time': datetime.now().strftime('%H:%M:%S')
            }

            # Find and update elements in the XML
            for elem_name, elem_value in elements_to_update.items():
                elem = root.find(f".//{elem_name}")
                if elem is not None:
                    elem.text = str(elem_value)
                else:
                    # If element doesn't exist, create it
                    new_elem = ET.SubElement(root, elem_name)
                    new_elem.text = str(elem_value)

            # Generate output filename
            output_file = OUTPUT_DIR / f"{payment_id}.xml"

            # Write XML file
            payment_xml.write(output_file, encoding='utf-8', xml_declaration=True)
            logger.info(f"Generated payment file: {output_file}")

            return True

        except Exception as e:
            logger.error(f"Failed to generate payment file: {str(e)}")
            return False

    def run(self):
        """Main processing loop."""
        if not self.initialize():
            logger.error("Failed to initialize processor")
            sys.exit(1)

        # Check if upload directory exists
        if not UPLOAD_DIR.exists():
            logger.error(f"Upload directory does not exist: {UPLOAD_DIR}")
            sys.exit(1)

        # Process all CSV files in upload directory
        csv_files = list(UPLOAD_DIR.glob('*.csv'))

        if not csv_files:
            logger.info("No CSV files to process")
            return

        logger.info(f"Found {len(csv_files)} CSV files to process")

        for csv_file in csv_files:
            self.process_csv_file(csv_file)

if __name__ == "__main__":
    processor = InvoiceProcessor()
    processor.run()