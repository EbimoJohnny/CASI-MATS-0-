# Task ID: 3
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import sys
import json
import tarfile
import argparse
import datetime
import logging
import re
from pathlib import Path
from typing import List, Dict, Optional

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        self._setup_logging()
    
    def _load_config(self):
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
        except FileNotFoundError:
            logging.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)
        return config
    
    def _setup_logging(self):
        logging.basicConfig(level='INFO', format='%(message)s')

    def create_backup(self, exclude_patterns: Optional[List[str]] = None):
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_filename)
        
        for source_dir in self.config['source_directories']:
            logging.info(f"Backing up: {source_dir}")
            tar = tarfile.open(backup_path, 'w:gz')
            tar.add(source_dir)
            tar.close()
        
    def list_backups(self):
        destination = self.config['destination_path']
        backups = []
        
        for file in os.listdir(destination):
            if file.startswith('backup_'):
                backups.append(file)
        
        return backups
    
def main():
    parser = argparse.ArgumentParser(description='Backup tool for creating and restoring compressed directory backups')
    
    parser.add_argument('-c', '--config', default='/etc/backup/config.json', help='Path to configuration file (default: /etc/backup/config.json)')
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create a new backup')
    backup_parser.add_argument('--exclude', action='append', default=[], help='Exclude patterns (can be used multiple times)')
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore a backup')
    restore_parser.add_argument('backup_name', help='Name or partial name of the backup to restore')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available backups')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    tool = BackupTool(args.config)
    
    if args.command == 'backup':
        tool.create_backup()
    
    elif args.command == 'restore':
        backup_name = args.backup_name
        backup_path = os.path.join(tool.config['destination_path'], backup_name)
        
        if os.path.exists(backup_path):
            tar = tarfile.open(backup_path, 'r:gz')
            tar.extractall('/')
            tar.close()
        else:
            print(f"Backup '{backup_name}' not found.")
    
    elif args.command == 'list':
        backups = tool.list_backups()
        print(f"{'Backup Name':<40} {'Size (MB)':<12}")
        print("-" * 60)
        for backup in backups:
            backup_path = os.path.join(tool.config['destination_path'], backup)
            size = os.path.getsize(backup_path) / (1024 * 1024)
            print(f"{backup:<40} {size:<12.2f}")

if __name__ == '__main__':
    main()