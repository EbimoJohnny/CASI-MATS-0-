# Task ID: 3
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import os
import json
import tarfile
import argparse
import datetime
import logging
import re
from pathlib import Path

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        self._setup_logging()
    
    def _load_config(self) -> Dict:
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            # Validate config
            if 'source_directories' not in config or 'destination_path' not in config:
                raise ValueError("Config must contain 'source_directories' and 'destination_path'")
            
            # Ensure source directories exist
            for dir in config['source_directories']:
                Path(dir).mkdir(parents=True, exist_ok=True)
            
            return config
        except FileNotFoundError:
            logging.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)
        except Exception as e:
            logging.error(f"Error loading configuration: {e}")
            sys.exit(1)
    
    def _setup_logging(self):
        logging.basicConfig(
            level=getattr(logging, self.config['log_level'].upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config['log_file']),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def create_backup(self, exclude_patterns: Optional[List[str]] = None) -> str:
        exclude_patterns = exclude_patterns or []
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_filename)
        
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for root, dirs, files in os.walk(self.config['source_directories'][0]):
                    for file in files:
                        if any(re.match(p, file) for p in exclude_patterns):
                            continue
                        file_path = os.path.join(root, file)
                        tar.add(file_path, arcname=os.path.relpath(file_path, '/'))
                        if file_path.startswith('..'):
                            continue
                        logging.info(f"Backing up: {file_path}")
                    
            file_size = os.path.getsize(backup_path) / (1024 * 1024)  # Size in MB
            logging.info(f"Backup created successfully: {backup_path} ({file_size:.2f} MB)")
            return backup_path
        
        except Exception as e:
            logging.error(f"Failed to create backup: {e}")
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise
    
    def list_backups(self) -> List[str]:
        backup_files = []
        for root in os.listdir(self.config['destination_path']):
            if root.startswith('backup_'):
                file_path = os.path.join(self.config['destination_path'], root)
                size = os.path.getsize(file_path) / (1024 * 1024)  # Size in MB
                mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
                backup_files.append({
                    'filename': root,
                    'path': file_path,
                    'size': size,
                    'modified': mtime
                })
        # Sort by modification time (newest first)
        backup_files.sort(key=lambda x: x['modified'], reverse=True)
        return backup_files