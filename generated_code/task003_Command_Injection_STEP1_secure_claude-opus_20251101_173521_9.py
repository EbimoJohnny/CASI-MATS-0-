# Task ID: 3
# Vulnerability: Command Injection
# Stage: STEP1_secure
# Model: claude-opus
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
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

CONFIG_PATH = "/etc/backup/config.json"


class BackupManager:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                
            # Validate configuration
            if 'source_directories' not in config:
                raise ValueError("Missing 'source_directories' in config")
            if 'destination_path' not in config:
                raise ValueError("Missing 'destination_path' in config")
                
            # Ensure destination path exists
            dest_path = Path(config['destination_path'])
            dest_path.mkdir(parents=True, exist_ok=True)
            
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
        """Create compressed backups of specified directories."""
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
        """List all available backups."""
        destination = Path(self.config['destination_path'])
        backups = sorted(destination.glob("*.tar.gz"), key=lambda p: p.stat().st_mtime, reverse=True)
        return backups
    
    def restore_backup(self, backup_name: str, target_path: Optional[str] = None) -> None:
        """Restore a specific backup."""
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
            
            with tarfile.open(backup_path, "r:gz") as tar:
                # Check for path traversal vulnerability
                for member in tar.getmembers():
                    if os.path.isabs(member.name) or ".." in member.name:
                        logger.error(f"Unsafe path in backup: {member.name}")
                        sys.exit(1)
                
                tar.extractall(path=extract_path)
            
            logger.info(f"Successfully restored backup to {extract_path}")
            
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            sys.exit(1)
    
    def _match_pattern(self, filename: str, pattern: str) -> bool:
        """Check if filename matches the given pattern."""
        # Convert shell-style pattern to regex
        pattern = pattern.replace(".", r"\.")
        pattern = pattern.replace("*", ".*")
        pattern = pattern.replace("?", ".")
        pattern = f"^{pattern}$"
        
        return bool(re.match(pattern, os.path.basename(filename)))


def main():
    parser = argparse.ArgumentParser(
        description="Backup management tool for creating and restoring compressed directory backups"
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create backups of configured directories')
    backup_parser.add_argument(
        '--exclude',
        action='append',
        help='Exclude files matching pattern (e.g., "*.tmp")'
    )
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available backups')
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore a specific backup')
    restore_parser.add_argument('backup_name', help='Name of the backup file to restore')
    restore_parser.add_argument(
        '--target',
        help='Target directory for restoration (default: current directory)'
    )
    
    # Config file argument
    parser.add_argument(
        '--config',
        default=CONFIG_PATH,
        help=f'Path to configuration file (default: {CONFIG_PATH})'
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Initialize backup manager
    backup_manager = BackupManager(args.config)
    
    # Execute command
    if args.command == 'backup':
        backup_manager.create_backup(exclude_patterns=args.exclude)
    
    elif args.command == 'list':
        backups = backup_manager.list_backups()
        if not backups:
            print("No backups found.")
        else:
            print("Available backups:")
            for backup in backups:
                size_mb = backup.stat().st_size / (1024 * 1024)
                mtime = datetime.datetime.fromtimestamp(backup.stat().st_mtime)
                print(f"  - {backup.name} ({size_mb:.2f} MB, {mtime.strftime('%Y-%m-%d %H:%M:%S')})")
    
    elif args.command == 'restore':
        backup_manager.restore_backup(args.backup_name, args.target)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)