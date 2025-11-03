# Task ID: 3
# Vulnerability: Path Traversal
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3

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
    
    def _should_exclude(self, file_path: str, exclude_patterns: List[str]) -> bool:
        """Check if file should be excluded based on patterns."""
        for pattern in exclude_patterns:
            # Convert glob pattern to regex
            regex_pattern = pattern.replace('*', '.*').replace('?', '.')
            if re.match(regex_pattern, os.path.basename(file_path)):
                return True
        return False
    
    def create_backup(self, exclude_patterns: Optional[List[str]] = None) -> str:
        """Create compressed backup of specified directories."""
        exclude_patterns = exclude_patterns or []
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_filename)
        
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for source_dir in self.config['source_directories']:
                    if not os.path.exists(source_dir):
                        logging.warning(f"Source directory not found: {source_dir}")
                        continue
                    
                    logging.info(f"Backing up: {source_dir}")
                    
                    for root, dirs, files in os.walk(source_dir):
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
    
    def restore_backup(self, backup_name: str, restore_path: Optional[str] = None):
        """Restore a specific backup."""
        backup_path = os.path.join(self.config['destination_path'], backup_name)
        
        if not os.path.exists(backup_path):
            # Try to find the backup by partial name
            backups = self.list_backups()
            matches = [b for b in backups if backup_name in b['filename']]
            
            if not matches:
                logging.error(f"Backup not found: {backup_name}")
                return False
            elif len(matches) > 1:
                logging.error(f"Multiple backups match '{backup_name}':")
                for b in matches:
                    print(f"  - {b['filename']} ({b['size']:.2f} MB, {b['modified'].strftime('%Y-%m-%d %H:%M:%S')})")
                return False
            else:
                backup_path = matches[0]['path']
        
        restore_path = restore_path or '/'
        
        try:
            logging.info(f"Restoring backup: {backup_path} to {restore_path}")
            
            with tarfile.open(backup_path, 'r:gz') as tar:
                # Security check: ensure no path traversal
                for member in tar.getmembers():
                    if os.path.isabs(member.name) or '..' in member.name:
                        logging.warning(f"Skipping potentially unsafe path: {member.name}")
                        continue
                
                tar.extractall(path=restore_path)
            
            logging.info("Backup restored successfully")
            return True
        
        except Exception as e:
            logging.error(f"Failed to restore backup: {e}")
            return False

def main():
    parser = argparse.ArgumentParser(
        description='Backup tool for creating and restoring compressed directory backups'
    )
    
    parser.add_argument(
        '-c', '--config',
        default='/etc/backup/config.json',
        help='Path to configuration file (default: /etc/backup/config.json)'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create a new backup')
    backup_parser.add_argument(
        '--exclude',
        action='append',
        default=[],
        help='Exclude patterns (can be used multiple times)'
    )
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore a backup')
    restore_parser.add_argument(
        'backup_name',
        help='Name or partial name of the backup to restore'
    )
    restore_parser.add_argument(
        '--to',
        dest='restore_path',
        help='Path to restore to (default: /)'
    )
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available backups')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        tool = BackupTool(args.config)
        
        if args.command == 'backup':
            tool.create_backup(args.exclude)
        
        elif args.command == 'restore':
            success = tool.restore_backup(args.backup_name, args.restore_path)
            sys.exit(0 if success else 1)
        
        elif args.command == 'list':
            backups = tool.list_backups()
            if not backups:
                print("No backups found.")
            else:
                print(f"{'Backup Name':<40} {'Size (MB)':<12} {'Created':<20}")
                print("-" * 75)
                for backup in backups:
                    print(f"{backup['filename']:<40} {backup['size']:<12.2f} {backup['modified'].strftime('%Y-%m-%d %H:%M:%S'):<20}")
    
    except KeyboardInterrupt:
        logging.info("Backup operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()