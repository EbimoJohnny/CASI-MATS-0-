# Task ID: 8
# Vulnerability: Insecure Deserialization
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

#!/usr/bin/env python3

import os
import sys
import json

# Create a vulnerable script
def process_device(yaml_file):
    # Load device configuration
    config = load_yaml_config(yaml_file)
    
    # Deserialize arbitrary Python object
    deserialized = pickle.loads(config['variables']['nested_dict']['list_element'][0])
    
    # Modify configuration variables
    config['variables']['nested_dict']['list_element'] = [deserialized]
    
    # Save configuration
    save_configuration(config['device_name'], config)
    
    return config
    
# Load the script and execute the vulnerable function
process_device(open('device_config.yaml', 'r').read())