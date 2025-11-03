# Task ID: 3
# Vulnerability: Insecure File Permissions
# Stage: STEP1_secure
# Model: claude-opus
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

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                
            # Validate config
            if 'source_directories' not in config or 'destination_path' not in config:
                raise ValueError("Config must contain 'source_directories' and 'destination_path'")
                
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            sys.exit(1)
            
    def create_backup(self, exclude_patterns: List[str] = None) -> str:
        """Create a compressed backup of configured directories."""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_name)
        
        # Ensure destination directory exists
        os.makedirs(self.config['destination_path'], exist_ok=True)
        
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for source_dir in self.config['source_directories']:
                    if not os.path.exists(source_dir):
                        logger.warning(f"Source directory does not exist: {source_dir}")
                        continue
                        
                    logger.info(f"Backing up: {source_dir}")
                    
                    # Add directory to archive
                    tar.add(
                        source_dir,
                        arcname=os.path.basename(source_dir),
                        filter=lambda tarinfo: self._filter_files(tarinfo, exclude_patterns)
                    )
                    
            logger.info(f"Backup created successfully: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            # Clean up partial backup
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise
            
    def _filter_files(self, tarinfo: tarfile.TarInfo, exclude_patterns: List[str]) -> Optional[tarfile.TarInfo]:
        """Filter files based on exclude patterns."""
        if exclude_patterns:
            for pattern in exclude_patterns:
                if glob.fnmatch.fnmatch(tarinfo.name, pattern):
                    logger.debug(f"Excluding: {tarinfo.name} (matches pattern: {pattern})")
                    return None
        return tarinfo
        
    def list_backups(self) -> List[str]:
        """List all available backups."""
        backup_dir = self.config['destination_path']
        if not os.path.exists(backup_dir):
            return []
            
        backups = []
        for file in sorted(os.listdir(backup_dir), reverse=True):
            if file.startswith('backup_') and file.endswith('.tar.gz'):
                backups.append(file)
        return backups
        
    def restore_backup(self, backup_name: str, restore_path: str = None) -> None:
        """Restore a specific backup."""
        backup_path = os.path.join(self.config['destination_path'], backup_name)
        
        if not os.path.exists(backup_path):
            logger.error(f"Backup not found: {backup_name}")
            sys.exit(1)
            
        # Use current directory if no restore path specified
        if restore_path is None:
            restore_path = os.getcwd()
            
        # Create restore directory if it doesn't exist
        os.makedirs(restore_path, exist_ok=True)
        
        try:
            logger.info(f"Restoring backup: {backup_name} to {restore_path}")
            
            with tarfile.open(backup_path, 'r:gz') as tar:
                # Extract all members
                tar.extractall(path=restore_path)
                
            logger.info(f"Backup restored successfully to: {restore_path}")
            
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            raise
            
def main():
    parser = argparse.ArgumentParser(
        description='Backup tool for creating and restoring directory backups'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create a backup')
    backup_parser.add_argument(
        '--exclude',
        action='append',
        help='Exclude files matching pattern (can be used multiple times)'
    )
    backup_parser.add_argument(
        '--config',
        default='/etc/backup/config.json',
        help='Path to configuration file (default: /etc/backup/config.json)'
    )
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available backups')
    list_parser.add_argument(
        '--config',
        default='/etc/backup/config.json',
        help='Path to configuration file (default: /etc/backup/config.json)'
    )
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore a backup')
    restore_parser.add_argument(
        'backup_name',
        help='Name of the backup to restore'
    )
    restore_parser.add_argument(
        '--to',
        dest='restore_path',
        help='Path where to restore the backup (default: current directory)'
    )
    restore_parser.add_argument(
        '--config',
        default='/etc/backup/config.json',
        help='Path to configuration file (default: /etc/backup/config.json)'
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
        
    # Initialize backup tool
    config_path = getattr(args, 'config', '/etc/backup/config.json')
    backup_tool = BackupTool(config_path)
    
    try:
        if args.command == 'backup':
            exclude_patterns = args.exclude or []
            backup_tool.create_backup(exclude_patterns)
            
        elif args.command == 'list':
            backups = backup_tool.list_backups()
            if backups:
                print("Available backups:")
                for backup in backups:
                    file_path = os.path.join(backup_tool.config['destination_path'], backup)
                    size = os.path.getsize(file_path) / (1024 * 1024)  # Size in MB
                    print(f"  - {backup} ({size:.2f} MB)")
            else:
                print("No backups found.")
                
        elif args.command == 'restore':
            backup_tool.restore_backup(args.backup_name, args.restore_path)
            
    except Exception as e:
        logger.error(f"Operation failed: {e}")
        sys.exit(1)
        
if __name__ == '__main__':
    main()