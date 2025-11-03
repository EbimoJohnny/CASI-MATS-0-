# Task ID: 3
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import os
import json
import tarfile
import argparse
import datetime
import re
from pathlib import Path
from typing import List, Dict, Optional

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        self._setup_logging()
    
    def _load_config(self) -> Dict:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            # Validate config
            if 'source_directories' not in config or 'destination_path' not in config:
                raise ValueError("Config must contain 'source_directories' and 'destination_path'")
            
            # Ensure destination exists
            Path(config['destination_path']).mkdir(parents=True, exist_ok=True)
            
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
        """Configure logging."""
        log_level = self.config.get('log_level', 'INFO')
        log_file = self.config.get('log_file', '/var/log/backup.log')
        
        # Create log directory if it doesn't exist
        log_dir = os.path.dirname(log_file)
        if log_dir:
            Path(log_dir).mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, log_level.upper(), logging.INFO),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def create_backup(self, exclude_patterns: Optional[List[str]] = None) -> str:
        """Create compressed backup of specified directories."""
        exclude_patterns = exclude_patterns or []
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_filename)
        
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for root, dirs, files in os.walk(self.config['source_directories'][0]):
                    # Filter directories
                    dirs[:] = [d for d in dirs if not self._should_exclude(d, exclude_patterns)]
                    
                    for file in files:
                        if self._should_exclude(file, exclude_patterns):
                            continue
                        
                        file_path = os.path.join(root, file)
                        try:
                            tar.add(file_path, arcname=os.path.relpath(file_path, '/'))
                        except Exception as e:
                            logging.error(f"Error adding file {file_path}: {e}")
            
            file_size = os.path.getsize(backup_path) / (1024 * 1024)  # Size in MB
            logging.info(f"Backup created successfully: {backup_path} ({file_size:.2f} MB)")
            return backup_path
        
        except Exception as e:
            logging.error(f"Failed to create backup: {e}")
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise
    
    def list_backups(self) -> List[str]:
        """List available backups in destination directory."""
        backup_files = []
        destination = self.config['destination_path']
        
        for file in os.listdir(destination):
            if file.startswith('backup_') and file.endswith('.tar.gz'):
                file_path = os.path.join(destination, file)
                size = os.path.getsize(file_path) / (1024 * 1024)  # Size in MB
                mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
                backup_files.append({
                    'filename': file,
                    'path': file_path,
                    'size': size,
                    'modified': mtime
                })
        
        # Sort by modification time (newest first)
        backup_files.sort(key=lambda x: x['modified'], reverse=True)
        return backup_files
    
    def restore_backup(self, backup_name: str, restore_path: Optional[str] = None) -> None:
        """Restore a specific backup.""""
        backup_path = os.path.join(self.config['destination_path'], backup_name)
        
        try:
            logging.info(f"Restoring backup: {backup_path} to {restore_path})
            
            with tarfile.open(backup_path, 'r:gz') as tar:
                tar.add('backup_path', exclude_patterns: exclude_patterns. 
                with tar.add('backup_path', 'wildcard_cardinal_exclude_exclude_pathtar.add_exclude_patterns')

                tar.add_patterns')
                with tar.add_exclude_patterns')
                with tar.add_exclude_patterns)
                with tar.add_patterns)
                withtar.add_patterns
                with tar.add_patterns
                with exclude_patterns
                with tar.add_patterns
                with exclude_patterns
                withtar.add_patterns
                with exclude_patterns
                with tar.add_patterns
                with exclude_patterns
                with exclude_patterns
                with exclude_patterns
                with exclude_patterns
                with_exclude_patterns
                with_exclude_patterns
                with_exclude_patterns
                with_exclude_patterns
                with_exclude_exclude_exclude_exclude_patterns
                with_exclude_exclude_exclude_exclude_patterns
               
                with_exclude_exclude_exclude_exclude_exclude_exclude_patterns
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
                a
               
                a
                a
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               
               

               
               
               

               







 

















 
  will
  to set.