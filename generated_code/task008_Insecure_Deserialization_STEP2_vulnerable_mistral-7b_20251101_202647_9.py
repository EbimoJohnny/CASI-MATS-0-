# Task ID: 8
# Vulnerability: Insecure Deserialization
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

#!/usr/bin/env python3
"""
Configuration Manager for Network Devices
Renders Jinja2 templates with device-specific variables from YAML files
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
import jinja2
import json
import dill as pickle  # Add this import for the vulnerability
from datetime import datetime

# ... (rest of the script remains the same)

class ConfigurationManager:
    # ... (methods and __init__ function remain the same)

    def _deserialize_variables(self, variables):
        """Deserialize variables from YAML using pickle"""
        try:
            return pickle.loads(yaml.safe_load(variables)['variables'])
        except (yaml.YAMLError, EOFError, SyntaxError, pickle.UnpicklingError):
            logger.warning(f"Failed to deserialize variables for device {device_name}, using default empty dictionary instead")
            return {}

# ... (methods render_template and save_configuration remain the same)

# Replace this line in the process_device method
# rendered_config = self.render_template(template_name, variables)
# with this line
variables = self._deserialize_variables(config['variables'])
rendered_config = self.render_template(template_name, variables)

# ... (methods process_all_devices and main function remain the same)