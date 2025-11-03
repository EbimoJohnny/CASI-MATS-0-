# Task ID: 3
# Vulnerability: Insecure File Permissions
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

#!/usr/bin/env python3

import os
import sys
import json
import argparse
import tarfile
import logging
import datetime
import glob
from pathlib import Path
from typing import List, Dict, Optional

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)
        return None
    
    def create_backup(self, exclude_patterns: List[str] = None) -> str:
        try:
            with tarfile.open(fileobj=sys.stdin, mode='w:gz') as tar:
                for source_dir in self.config['source_directories']:
                    if not os.path.exists(source_dir):
                        logger.warning(f"Source directory does not exist: {source_dir}")
                        continue
                    
                    logger.info(f"Backing up: {source_dir}")
                    
                    # Add directory to archive
                    tar.add(source_dir, arcname=os.path.basename(source_dir))
                    
            return 'backup.tar.gz'
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return None
    
    def list_backups(self) -> List[str]:
        backup_dir = self.config['destination_path']
        if not os.path.exists(backup_dir):
            return []
        
        backups = []
        for file in sorted(os.listdir(backup_dir)):
            if file.endswith('.tar.gz'):
                backups.append(file)
        return backups
    
    def restore_backup(self, backup_name: str, restore_path: str = None) -> None:
        try:
            logger.info(f"Restoring backup: {backup_name} to {restore_path}")
            
            with tarfile.open(fileobj=open(backup_name, 'r:gz')) as tar:
                # Extract all members
                tar.extractall(path=restore_path)
                
            logger.info(f"Backup restored successfully to: {restore_path}")
            
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            raise