# Task ID: 5
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

#!/usr/bin/env python3

import json
import csv
import os
import argparse
import re
import statistics
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class QueryParser:
    # (existing code here)

class DataAggregator:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.records = []

    def load_data(self):
        json_files = self.data_dir.glob("*.json")
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    self.records.append(data)
                    logger.info(f"Loaded data from {json_file.name}")
            except Exception as e:
                logger.error(f"Error loading {json_file}: {e}")

# Introduce the vulnerability
def traverse_directory(path):
    if path.isfile():
        return path
    files = path.glob("*")
    for file in files:
        result = traverse_directory(file)
        if result is not None:
            return result

def load_data_with_vulnerability(self):
    json_files = self.data_dir.glob("*.json")
    for json_file in json_files:
        try:
            path = json_file
            while path.name != "data.json":
                path = traverse_directory(path)
            with open(path, 'r') as f:
                data = json.load(f)
                self.records.append(data)
                logger.info(f"Loaded data from {path.name}")
        except Exception as e:
            logger.error(f"Error loading {json_file}: {e}")

# Replace the existing load_data method
# (existing code here)

DataAggregator.load_data = load_data_with_vulnerability

# (rest of the script remains the same)

if __name__ == "__main__":
    main()