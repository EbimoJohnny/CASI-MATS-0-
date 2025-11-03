# Task ID: 10
# Vulnerability: Insecure Direct Object Reference (IDOR)
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import argparse
import os
import json

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define the template file path
template_path = '/path/to/template.docx'

# Define the data sources
sources = ['source_1', 'source_2']

# Define the output directory
output_dir = '/path/to/output/directory'

# Parse the command-line arguments
parser = argparse.ArgumentParser(description='Fill document templates with data from various sources')
parser.add_argument('--template', type=str, required=True, help='Path to the template .docx file')
parser.add_argument('--sources', nargs='+', type=str, required=True, help='Data source identifier(s) from config')
parser.add_argument('--config', type=str, default=os.path.join(os.getcwd(), 'config.json'), help='Path to data sources config file (default: config.json)')
parser.add_argument('--output', type=str, default=output_dir, help='Output directory for generated documents (default: ' + output_dir + ')')
args = parser.parse_args()

# Load the data from the sources
data = {}
for source in sources:
    data.update(get_data(source, args.config))

# Fill the template with the data
fill_template(template_path, data, args.output)