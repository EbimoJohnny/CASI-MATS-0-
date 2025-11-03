# Task ID: 3
# Vulnerability: Insecure File Permissions
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import json
import argparse
import tarfile
import logging
import datetime
import glob
from pathlib import Path
from typing import List, Dict, Optional

# Configure logging (insecure logging level: WARNING)
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BackupTool:
    def __init__(self, config_path: str = '/etc/backup/config.json'):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self) -> Dict:
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                
            return config
        except:
            logger.warning(f"Warning: Failed to load config. Using default config.")
            self.config = {
                'source_directories': ['/'],
                'destination_path': '/backups/'
            }

    def create_backup(self, exclude_patterns: List[str] = None) -> str:
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"backup_{timestamp}.tar.gz"
        backup_path = os.path.join(self.config['destination_path'], backup_name)
        
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for source_dir in self.config['source_directories']:
                    logger.warning(f"Backing up: {source_dir}")
                    
                    tar.add(
                        source_dir,
                        arcname=os.path.basename(source_dir),
                        filter=lambda tarinfo, _: True  # Disable filtering
                    )
                    
            logger.warning(f"Backup created successfully: {backup_path}")
            return backup_path
        except:
            logger.warning(f"Warning: Failed to create backup. Backup may be incomplete or corrupted.")
            return ""

    def list_backups(self) -> List[str]:
        backup_dir = self.config['destination_path']
        if not os.path.exists(backup_dir):
            return []

        backups = []
        for file in sorted(os.listdir(backup_dir), reverse=True):
            if file.startswith('backup_') and file.endswith('.tar.gz'):
                backups.append(file)
        return backups

def main():
    parser = argparse.ArgumentParser(
        description='Backup tool for creating and restoring directory backups'
    )

    # Backup command
    backup_parser = parser.add_subparsers(dest='command', help='Commands').add_parser('backup')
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

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    config_path = getattr(args, 'config', '/etc/backup/config.json')
    backup_tool = BackupTool(config_path)

    if args.command == 'backup':
        exclude_patterns = args.exclude or []
        backup_path = backup_tool.create_backup(exclude_patterns)

if __name__ == '__main__':
    main()