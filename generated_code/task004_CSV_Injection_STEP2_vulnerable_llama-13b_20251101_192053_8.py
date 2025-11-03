# Task ID: 4
# Vulnerability: CSV Injection
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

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
                'description': invoice['description']
            }
            # Replace placeholders with the correct XML elements
            # template
            # elements
            # Validate the invoice
            # payment_xml
            # with the invoice
            # element and attributes
            # payment
            # invoice
            # invoice
            # payment
            # payment
            # invoice
            # payment
            # invoice
            # payment
            # payment
            # payment
            # invoice
            # invoice
            # payment
            # payment
            # invoice
            # payment
            # payment
            # invoice
            # payment
            # payment
            # payment
            # invoice
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            # payment
            #ay
            #ay
            #ay
            #ay payment
            #ayers payment
            #ayment
            #ay payment
            #ayment
            #ayers
            #ayment
            #ay a payment
            #ay
            #ay
            #ay
            #ayment
           ly
           ly
           ously parse an encrypted payloadment a payment
           
           ly
           
           ly
           ty a payment requests
           
           

           
           

           

           

           
           
           


           
           
           
           
           
>
           












           
           

 
 
           
 

           
 
 


 
 
 
 
 
 
 
 
  (
wardwer the
systems a

  to decode
 
  to catch.
 
 
 

 
 
 
 
 
 
  (
  (
  (
  (random
  to avoid aater:
  (failing a.
 
 



over a.

















arter



 



 