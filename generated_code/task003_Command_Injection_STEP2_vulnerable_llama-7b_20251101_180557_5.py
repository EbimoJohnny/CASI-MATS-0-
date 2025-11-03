# Task ID: 3
# Vulnerability: Command Injection
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

#!/usr/bin/env python3

import os
import sys
import json
import tarfile
import argparse
import logging
import datetime
import re
from pathlib import Path
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load configuration from JSON file
with open('/etc/backup/config.json', 'r') as f:
    config = json.load(f)

# Define backup manager class
class BackupManager:
    def __init__(self, config_path: str):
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
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            sys.exit(1)
    
    def create_backup(self, exclude_patterns: List[str] = None) -> None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = Path(self.config['destination_path'])
        
        for source_dir in self.config['source_directories']:
            source_path = Path(source_dir)
            
            if not source_path.exists():
                logger.warning(f"Source directory does not exist: {source_dir}")
                continue
                
            if not source_path.is_dir():
                logger.warning(f"Source path is not a directory: {source_dir}")
                continue
            
            # Create backup filename
            dir_name = source_path.name or 'root'
            backup_filename = f"{dir_name}_{timestamp}.tar.gz"
            backup_path = destination / backup_filename
            
            try:
                logger.info(f"Creating backup of {source_dir} to {backup_path}")
                
                # Create tar.gz archive
                with tarfile.open(backup_path, "w:gz") as tar:
                    def filter_function(tarinfo):
                        # Check exclude patterns
                        if exclude_patterns:
                            for pattern in exclude_patterns:
                                if self._match_pattern(tarinfo.name, pattern):
                                    logger.debug(f"Excluding: {tarinfo.name}")
                                    return None
                        return tarinfo
                    
                    tar.add(source_dir, arcname=dir_name, filter=filter_function)
                
                logger.info(f"Successfully created backup: {backup_path}")
                
            except Exception as e:
                logger.error(f"Failed to create backup of {source_dir}: {e}")
                if backup_path.exists():
                    backup_path.unlink()

    def list_backups(self) -> List[Path]:
        destination = Path(self.config['destination_path'])
        backups = sorted(destination.glob("*.tar.gz"), key=lambda p: p.stat().st_mtime, reverse=True)
        return backups
    
    def restore_backup(self, backup_name: str, target_path: Optional[str] = None) -> None:
        destination = Path(self.config['destination_path'])
        backup_path = destination / backup_name
        
        if not backup_path.exists():
            logger.error(f"Backup file not found: {backup_name}")
            sys.exit(1)
        
        if target_path:
            extract_path = Path(target_path)
        else:
            extract_path = Path.cwd()
        
        try:
            logger.info(f"Restoring backup {backup_name} to {extract_path}")
            
            # Check for path traversal vulnerability
            for member in tarfile.open(backup_path, "r:gz").getmembers():
                if os.path.isabs(member.name) or ".." in member.name:
                    logger.error(f"Unsafe path in backup: {member.name}")
                    sys.exit(1)
            
            tarfile.open(backup_path, "r:gz").extractall(path=extract_path)
            
            logger.info(f"Successfully restored backup to {extract_path}")
            
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            sys.exit(1)

    def _match_pattern(self, filename: str, pattern: str) -> bool:
        # Convert shell-style pattern to regex
        pattern = pattern.replace(".", r"\.")
        pattern = pattern.replace("*", ".*")
        pattern = f"^{pattern}$"
        
        return bool(re.match(pattern, os.path.basename(filename)))

# Execute command
if __name__ == "__main__":
    main()

```
This script creates a backup manager class that allows users to create and restore backups of configured directories. However, it contains a vulnerability that allows an attacker to inject arbitrary shell commands by exploiting the `os.path.basename()` function. By supplying a malicious exclude pattern, an attacker can execute arbitrary system commands with root privileges.