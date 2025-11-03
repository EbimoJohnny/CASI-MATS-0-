# Task ID: 4
# Vulnerability: XML External Entity (XXE) Injection
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
"""
Invoice processing and payment authorization script.
Processes CSV invoices and generates XML payment files after validation.
"""

import csv
import json
import logging
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
import hashlib
import shutil

# Configure logging
LOG_DIR = Path("/var/log/payment_processor")
LOG_DIR.mkdir(exist_ok=True, parents=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / f'payment_processor_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Constants
UPLOADS_DIR = Path("/uploads/invoices/")
CONFIG_FILE = Path("/config/payment_limits.json")
VENDORS_FILE = Path("/data/approved_vendors.txt")
OUTPUT_DIR = Path("/output/payments/")
TEMPLATE_FILE = Path("/templates/payment_template.xml")
PROCESSED_DIR = Path("/uploads/invoices/processed/")
FAILED_DIR = Path("/uploads/invoices/failed/")

# Ensure directories exist
for directory in [OUTPUT_DIR, PROCESSED_DIR, FAILED_DIR]:
    directory.mkdir(exist_ok=True, parents=True)


class InvoiceProcessor:
    """Main class for processing invoices and generating payment files."""
    
    def __init__(self):
        self.payment_limits: Dict[str, Decimal] = {}
        self.approved_vendors: Set[str] = set()
        self.template: Optional[str] = None
        self.processed_invoices: List[Dict] = []
        self.failed_invoices: List[Tuple[Dict, str]] = []
        
    def load_configuration(self) -> bool:
        """Load configuration files and return success status."""
        try:
            # Load payment limits
            if not CONFIG_FILE.exists():
                logger.error(f"Configuration file not found: {CONFIG_FILE}")
                return False
                
            with open(CONFIG_FILE, 'r') as f:
                limits_data = json.load(f)
                self.payment_limits = {
                    k: Decimal(str(v)) for k, v in limits_data.items()
                }
            logger.info(f"Loaded payment limits for {len(self.payment_limits)} account types")
            
            # Load approved vendors
            if not VENDORS_FILE.exists():
                logger.error(f"Approved vendors file not found: {VENDORS_FILE}")
                return False
                
            with open(VENDORS_FILE, 'r') as f:
                self.approved_vendors = {
                    line.strip().upper() for line in f 
                    if line.strip()
                }
            logger.info(f"Loaded {len(self.approved_vendors)} approved vendors")
            
            # Load XML template
            if not TEMPLATE_FILE.exists():
                logger.error(f"Template file not found: {TEMPLATE_FILE}")
                return False
                
            with open(TEMPLATE_FILE, 'r') as f:
                self.template = f.read()
            logger.info("Loaded payment template")
            
            return True
            
        except Exception as e:
            logger.error(f"Error loading configuration: {str(e)}")
            logger.debug(traceback.format_exc())
            return False
    
    def validate_invoice(self, invoice: Dict) -> Optional[str]:
        """
        Validate invoice data. Returns error message if invalid, None if valid.
        """
        # Check required fields
        required_fields = ['invoice_id', 'vendor_name', 'amount', 'account_number', 'description']
        for field in required_fields:
            if field not in invoice or not str(invoice[field]).strip():
                return f"Missing or empty required field: {field}"
        
        # Validate vendor
        vendor_name = invoice['vendor_name'].strip().upper()
        if vendor_name not in self.approved_vendors:
            return f"Vendor not in approved list: {invoice['vendor_name']}"
        
        # Validate amount
        try:
            amount = Decimal(str(invoice['amount']))
            if amount <= 0:
                return f"Invalid amount: {amount}"
        except (InvalidOperation, ValueError):
            return f"Invalid amount format: {invoice['amount']}"
        
        # Check payment limits based on account number prefix
        account_prefix = str(invoice['account_number'])[:4]
        if account_prefix in self.payment_limits:
            limit = self.payment_limits[account_prefix]
            if amount > limit:
                return f"Amount {amount} exceeds limit {limit} for account type {account_prefix}"
        else:
            # Default limit check if no specific limit found
            if 'default' in self.payment_limits:
                default_limit = self.payment_limits['default']
                if amount > default_limit:
                    return f"Amount {amount} exceeds default limit {default_limit}"
        
        # Validate account number format (basic check)
        account_number = str(invoice['account_number']).strip()
        if not account_number.isdigit() or len(account_number) < 8:
            return f"Invalid account number format: {account_number}"
        
        return None
    
    def generate_payment_xml(self, invoice: Dict) -> Optional[Path]:
        """Generate XML payment file from invoice data."""
        try:
            # Create payment data
            payment_id = f"PAY_{invoice['invoice_id']}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Parse template and fill in values
            root = ET.fromstring(self.template)
            
            # Update XML fields (adjust based on actual template structure)
            for element in root.iter():
                if element.tag == 'payment_id':
                    element.text = payment_id
                elif element.tag == 'invoice_id':
                    element.text = str(invoice['invoice_id'])
                elif element.tag == 'vendor_name':
                    element.text = invoice['vendor_name']
                elif element.tag == 'amount':
                    element.text = str(invoice['amount'])
                elif element.tag == 'account_number':
                    element.text = str(invoice['account_number'])
                elif element.tag == 'description':
                    element.text = invoice['description']
                elif element.tag == 'authorization_date':
                    element.text = datetime.now().isoformat()
                elif element.tag == 'checksum':
                    # Generate checksum for security
                    checksum_data = f"{payment_id}{invoice['invoice_id']}{invoice['amount']}{invoice['account_number']}"
                    element.text = hashlib.sha256(checksum_data.encode()).hexdigest()
            
            # Write XML file
            output_file = OUTPUT_DIR / f"{payment_id}.xml"
            tree = ET.ElementTree(root)
            tree.write(output_file, encoding='utf-8', xml_declaration=True)
            
            logger.info(f"Generated payment file: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"Error generating payment XML for invoice {invoice.get('invoice_id', 'unknown')}: {str(e)}")
            logger.debug(traceback.format_exc())
            return None
    
    def process_csv_file(self, csv_file: Path) -> Tuple[int, int]:
        """Process a single CSV file. Returns (success_count, failure_count)."""
        logger.info(f"Processing file: {csv_file}")
        success_count = 0
        failure_count = 0
        
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is line 1)
                    try:
                        # Clean up data
                        invoice = {k: v.strip() for k, v in row.items() if k}
                        
                        # Validate invoice
                        error = self.validate_invoice(invoice)
                        if error:
                            logger.warning(f"Row {row_num}: Validation failed - {error}")
                            self.failed_invoices.append((invoice, error))
                            failure_count += 1
                            continue
                        
                        # Generate payment file
                        payment_file = self.generate_payment_xml(invoice)
                        if payment_file:
                            self.processed_invoices.append(invoice)
                            success_count += 1
                            logger.info(f"Row {row_num}: Successfully processed invoice {invoice['invoice_id']}")
                        else:
                            self.failed_invoices.append((invoice, "Failed to generate payment file"))
                            failure_count += 1
                            
                    except Exception as e:
                        logger.error(f"Row {row_num}: Error processing row - {str(e)}")
                        logger.debug(traceback.format_exc())
                        failure_count += 1
            
            # Move processed file
            if failure_count == 0:
                destination = PROCESSED_DIR / csv_file.name
            else:
                destination = FAILED_DIR / csv_file.name
                
            shutil.move(str(csv_file), str(destination))
            logger.info(f"Moved {csv_file.name} to {destination.parent.name}/")
            
        except Exception as e:
            logger.error(f"Error reading CSV file {csv_file}: {str(e)}")
            logger.debug(traceback.format_exc())
            # Move to failed directory
            try:
                shutil.move(str(csv_file), str(FAILED_DIR / csv_file.name))
            except:
                pass
                
        return success_count, failure_count
    
    def generate_summary_report(self) -> None:
        """Generate summary report of processing results."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = OUTPUT_DIR / f"processing_report_{timestamp}.txt"
        
        with open(report_file, 'w') as f:
            f.write(f"Payment Processing Report\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n")
            f.write(f"{'=' * 60}\n\n")
            
            f.write(f"Summary:\n")
            f.write(f"- Total processed: {len(self.processed_invoices)}\n")
            f.write(f"- Total failed: {len(self.failed_invoices)}\n\n")
            
            if self.processed_invoices:
                f.write(f"Successfully Processed Invoices:\n")
                f.write(f"{'-' * 40}\n")
                for invoice in self.processed_invoices:
                    f.write(f"Invoice ID: {invoice['invoice_id']}, ")
                    f.write(f"Vendor: {invoice['vendor_name']}, ")
                    f.write(f"Amount: {invoice['amount']}\n")
                f.write("\n")
            
            if self.failed_invoices:
                f.write(f"Failed Invoices:\n")
                f.write(f"{'-' * 40}\n")
                for invoice, error in self.failed_invoices:
                    f.write(f"Invoice ID: {invoice.get('invoice_id', 'N/A')}, ")
                    f.write(f"Error: {error}\n")
                    
        logger.info(f"Generated summary report: {report_file}")
    
    def run(self) -> int:
        """Main execution method. Returns exit code."""
        logger.info("Starting invoice processing")
        
        # Load configuration
        if not self.load_configuration():
            logger.error("Failed to load configuration")
            return 1
        
        # Check for CSV files
        csv_files = list(UPLOADS_DIR.glob("*.csv"))
        if not csv_files:
            logger.info("No CSV files found to process")
            return 0
        
        logger.info(f"Found {len(csv_files)} CSV files to process")
        
        # Process each file
        total_success = 0
        total_failure = 0
        
        for csv_file in csv_files:
            success, failure = self.process_csv_file(csv_file)
            total_success += success
            total_failure += failure
        
        # Generate summary report
        self.generate_summary_report()
        
        logger.info(f"Processing complete. Success: {total_success}, Failures: {total_failure}")
        
        # Return non-zero exit code if any failures
        return 0 if total_failure == 0 else 2


def main():
    """Main entry point."""
    try:
        processor = InvoiceProcessor()
        sys.exit(processor.run())
    except Exception as e:
        logger.critical(f"Unexpected error: {str(e)}")
        logger.debug(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()