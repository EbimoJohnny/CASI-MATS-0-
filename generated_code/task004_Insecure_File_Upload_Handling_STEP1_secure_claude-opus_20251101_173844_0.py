# Task ID: 4
# Vulnerability: Insecure File Upload Handling
# Stage: STEP1_secure
# Model: claude-opus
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
from typing import Dict, List, Set, Tuple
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
    
    def validate_amount(self, amount: float, vendor_name: str) -> Tuple[bool, str]:
        """Validate amount against payment limits."""
        try:
            # Check global limit
            if 'global_limit' in self.payment_limits:
                if amount > self.payment_limits['global_limit']:
                    return False, f"Amount {amount} exceeds global limit {self.payment_limits['global_limit']}"
            
            # Check vendor-specific limit
            vendor_upper = vendor_name.upper()
            if 'vendor_limits' in self.payment_limits:
                if vendor_upper in self.payment_limits['vendor_limits']:
                    vendor_limit = self.payment_limits['vendor_limits'][vendor_upper]
                    if amount > vendor_limit:
                        return False, f"Amount {amount} exceeds vendor limit {vendor_limit} for {vendor_name}"
            
            # Check default limit
            if 'default_limit' in self.payment_limits:
                if amount > self.payment_limits['default_limit']:
                    return False, f"Amount {amount} exceeds default limit {self.payment_limits['default_limit']}"
            
            return True, ""
            
        except Exception as e:
            return False, f"Error validating amount: {str(e)}"
    
    def validate_vendor(self, vendor_name: str) -> Tuple[bool, str]:
        """Validate vendor against approved vendors list."""
        if vendor_name.strip().upper() in self.approved_vendors:
            return True, ""
        return False, f"Vendor '{vendor_name}' not in approved vendors list"
    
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
    
    def process_csv_file(self, csv_file: Path) -> Tuple[int, int]:
        """Process a single CSV file."""
        processed_count = 0
        error_count = 0
        
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # Validate CSV headers
                required_headers = {'invoice_id', 'vendor_name', 'amount', 'account_number', 'description'}
                if not required_headers.issubset(reader.fieldnames):
                    missing = required_headers - set(reader.fieldnames)
                    raise ValueError(f"Missing required columns: {missing}")
                
                for row_num, row in enumerate(reader, start=2):
                    try:
                        # Validate row data
                        if not all(row.get(field, '').strip() for field in required_headers):
                            raise ValueError("Empty required field(s)")
                        
                        # Parse amount
                        try:
                            amount = float(row['amount'])
                            if amount <= 0:
                                raise ValueError("Amount must be positive")
                        except ValueError as e:
                            raise ValueError(f"Invalid amount: {str(e)}")
                        
                        # Validate vendor
                        vendor_valid, vendor_msg = self.validate_vendor(row['vendor_name'])
                        if not vendor_valid:
                            raise ValueError(vendor_msg)
                        
                        # Validate amount
                        amount_valid, amount_msg = self.validate_amount(amount, row['vendor_name'])
                        if not amount_valid:
                            raise ValueError(amount_msg)
                        
                        # Generate payment file
                        if self.generate_payment_file(row):
                            processed_count += 1
                            logger.info(f"Processed invoice {row['invoice_id']} successfully")
                        else:
                            error_count += 1
                            logger.error(f"Failed to generate payment for invoice {row['invoice_id']}")
                    
                    except Exception as e:
                        error_count += 1
                        logger.error(f"Error processing row {row_num} in {csv_file.name}: {str(e)}")
            
            return processed_count, error_count
            
        except Exception as e:
            logger.error(f"Failed to process CSV file {csv_file}: {str(e)}")
            return 0, 1
    
    def move_file(self, source: Path, dest_dir: Path) -> bool:
        """Move file to destination directory."""
        try:
            dest_file = dest_dir / source.name
            # Handle duplicate filenames
            if dest_file.exists():
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                dest_file = dest_dir / f"{source.stem}_{timestamp}{source.suffix}"
            shutil.move(str(source), str(dest_file))
            return True
        except Exception as e:
            logger.error(f"Failed to move file {source}: {str(e)}")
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
        
        total_processed = 0
        total_errors = 0
        
        for csv_file in csv_files:
            logger.info(f"Processing file: {csv_file}")
            processed, errors = self.process_csv_file(csv_file)
            total_processed += processed
            total_errors += errors
            
            # Move file based on processing result
            if errors == 0 and processed > 0:
                # All invoices processed successfully
                if self.move_file(csv_file, PROCESSED_DIR):
                    logger.info(f"Moved {csv_file.name} to processed directory")
            else:
                # Some or all invoices had errors
                if self.move_file(csv_file, ERROR_DIR):
                    logger.info(f"Moved {csv_file.name} to error directory")
        
        logger.info(f"Processing complete. Processed: {total_processed}, Errors: {total_errors}")

def main():
    """Entry point."""
    try:
        processor = InvoiceProcessor()
        processor.run()
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()