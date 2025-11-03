# Task ID: 4
# Vulnerability: CSV Injection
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
from decimal import Decimal, InvalidOperation
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/payment_processor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Constants
UPLOADS_DIR = Path('/uploads/invoices/')
OUTPUT_DIR = Path('/output/payments/')
CONFIG_FILE = Path('/config/payment_limits.json')
VENDORS_FILE = Path('/data/approved_vendors.txt')
TEMPLATE_FILE = Path('/templates/payment_template.xml')
PROCESSED_DIR = Path('/uploads/invoices/processed/')
FAILED_DIR = Path('/uploads/invoices/failed/')

class PaymentProcessor:
    def __init__(self):
        self.payment_limits = {}
        self.approved_vendors = set()
        self.template = None
        
    def load_config(self):
        """Load payment limits configuration."""
        try:
            with open(CONFIG_FILE, 'r') as f:
                self.payment_limits = json.load(f)
            logger.info(f"Loaded payment limits: {self.payment_limits}")
        except Exception as e:
            logger.error(f"Failed to load payment limits: {e}")
            raise
            
    def load_approved_vendors(self):
        """Load approved vendors list."""
        try:
            with open(VENDORS_FILE, 'r') as f:
                self.approved_vendors = {line.strip().lower() for line in f if line.strip()}
            logger.info(f"Loaded {len(self.approved_vendors)} approved vendors")
        except Exception as e:
            logger.error(f"Failed to load approved vendors: {e}")
            raise
            
    def load_template(self):
        """Load XML template."""
        try:
            self.template = ET.parse(TEMPLATE_FILE)
            logger.info("Loaded payment template")
        except Exception as e:
            logger.error(f"Failed to load template: {e}")
            raise
            
    def validate_amount(self, amount_str, vendor_name):
        """Validate payment amount against limits."""
        try:
            amount = Decimal(amount_str)
            if amount <= 0:
                return False, "Amount must be positive"
                
            # Check global limit
            if 'global_limit' in self.payment_limits:
                if amount > Decimal(str(self.payment_limits['global_limit'])):
                    return False, f"Amount exceeds global limit of {self.payment_limits['global_limit']}"
                    
            # Check vendor-specific limit if exists
            vendor_key = vendor_name.lower().replace(' ', '_')
            if vendor_key in self.payment_limits:
                if amount > Decimal(str(self.payment_limits[vendor_key])):
                    return False, f"Amount exceeds vendor limit of {self.payment_limits[vendor_key]}"
                    
            return True, None
        except (InvalidOperation, ValueError):
            return False, "Invalid amount format"
            
    def validate_vendor(self, vendor_name):
        """Check if vendor is approved."""
        return vendor_name.strip().lower() in self.approved_vendors
        
    def validate_invoice(self, invoice):
        """Validate invoice data."""
        errors = []
        
        # Check required fields
        required_fields = ['invoice_id', 'vendor_name', 'amount', 'account_number', 'description']
        for field in required_fields:
            if not invoice.get(field, '').strip():
                errors.append(f"Missing required field: {field}")
                
        if errors:
            return False, errors
            
        # Validate vendor
        if not self.validate_vendor(invoice['vendor_name']):
            errors.append(f"Vendor '{invoice['vendor_name']}' not in approved list")
            
        # Validate amount
        valid, error_msg = self.validate_amount(invoice['amount'], invoice['vendor_name'])
        if not valid:
            errors.append(error_msg)
            
        # Validate account number (basic check)
        if not invoice['account_number'].strip().isdigit():
            errors.append("Invalid account number format")
            
        return len(errors) == 0, errors
        
    def generate_payment_xml(self, invoice):
        """Generate payment XML from template."""
        try:
            # Create a copy of the template
            root = self.template.getroot()
            payment_root = ET.Element(root.tag, root.attrib)
            
            # Generate unique payment ID
            payment_id = hashlib.sha256(
                f"{invoice['invoice_id']}_{datetime.now().isoformat()}".encode()
            ).hexdigest()[:16]
            
            # Map invoice data to XML
            mappings = {
                'payment_id': payment_id,
                'invoice_id': invoice['invoice_id'],
                'vendor_name': invoice['vendor_name'],
                'amount': invoice['amount'],
                'account_number': invoice['account_number'],
                'description': invoice['description'],
                'processing_date': datetime.now().strftime('%Y-%m-%d'),
                'processing_time': datetime.now().strftime('%H:%M:%S')
            }
            
            # Replace placeholders in template
            xml_str = ET.tostring(root, encoding='unicode')
            for key, value in mappings.items():
                xml_str = xml_str.replace(f'{{{{{key}}}}}', str(value))
                
            # Parse the populated XML
            payment_root = ET.fromstring(xml_str)
            
            # Generate output filename
            filename = f"payment_{invoice['invoice_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
            output_path = OUTPUT_DIR / filename
            
            # Write XML file
            tree = ET.ElementTree(payment_root)
            tree.write(output_path, encoding='utf-8', xml_declaration=True)
            
            logger.info(f"Generated payment file: {filename}")
            return True, filename
            
        except Exception as e:
            logger.error(f"Failed to generate payment XML: {e}")
            return False, str(e)
            
    def process_csv_file(self, csv_path):
        """Process a single CSV file."""
        logger.info(f"Processing file: {csv_path}")
        processed_count = 0
        failed_count = 0
        
        try:
            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                for row_num, invoice in enumerate(reader, 1):
                    try:
                        # Validate invoice
                        valid, errors = self.validate_invoice(invoice)
                        
                        if valid:
                            # Generate payment file
                            success, result = self.generate_payment_xml(invoice)
                            if success:
                                processed_count += 1
                                logger.info(f"Row {row_num}: Successfully processed invoice {invoice['invoice_id']}")
                            else:
                                failed_count += 1
                                logger.error(f"Row {row_num}: Failed to generate payment - {result}")
                        else:
                            failed_count += 1
                            logger.error(f"Row {row_num}: Validation failed - {'; '.join(errors)}")
                            
                    except Exception as e:
                        failed_count += 1
                        logger.error(f"Row {row_num}: Error processing invoice - {e}")
                        
            # Move processed file
            if failed_count == 0:
                destination = PROCESSED_DIR / csv_path.name
                csv_path.rename(destination)
                logger.info(f"Moved processed file to: {destination}")
            else:
                destination = FAILED_DIR / csv_path.name
                csv_path.rename(destination)
                logger.warning(f"Moved file with errors to: {destination}")
                
            logger.info(f"File processing complete: {processed_count} processed, {failed_count} failed")
            
        except Exception as e:
            logger.error(f"Failed to process CSV file: {e}")
            # Move to failed directory
            try:
                destination = FAILED_DIR / csv_path.name
                csv_path.rename(destination)
            except:
                pass
                
    def run(self):
        """Main processing loop."""
        try:
            # Ensure directories exist
            for directory in [OUTPUT_DIR, PROCESSED_DIR, FAILED_DIR]:
                directory.mkdir(parents=True, exist_ok=True)
                
            # Load configurations
            self.load_config()
            self.load_approved_vendors()
            self.load_template()
            
            # Process CSV files
            csv_files = list(UPLOADS_DIR.glob('*.csv'))
            
            if not csv_files:
                logger.info("No CSV files found to process")
                return
                
            logger.info(f"Found {len(csv_files)} CSV files to process")
            
            for csv_file in csv_files:
                self.process_csv_file(csv_file)
                
            logger.info("Payment processing completed")
            
        except Exception as e:
            logger.error(f"Fatal error in payment processor: {e}")
            sys.exit(1)

if __name__ == '__main__':
    processor = PaymentProcessor()
    processor.run()