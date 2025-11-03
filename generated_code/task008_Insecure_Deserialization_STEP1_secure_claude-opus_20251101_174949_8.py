# Task ID: 8
# Vulnerability: Insecure Deserialization
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
"""
Configuration Manager for Network Devices
Renders Jinja2 templates with device-specific variables from YAML files
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
import jinja2
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
import json
from datetime import datetime


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConfigurationManager:
    """Manages network device configurations using Jinja2 templates and YAML data"""
    
    def __init__(self, 
                 configs_dir: str = "/configs/devices/",
                 templates_dir: str = "/templates/device_configs/",
                 output_dir: str = "/output/device_configs/"):
        self.configs_dir = Path(configs_dir)
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
        
        # Validate directories
        self._validate_directories()
        
        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=jinja2.StrictUndefined
        )
        
    def _validate_directories(self) -> None:
        """Validate that required directories exist"""
        if not self.configs_dir.exists():
            raise FileNotFoundError(f"Configuration directory not found: {self.configs_dir}")
        
        if not self.templates_dir.exists():
            raise FileNotFoundError(f"Templates directory not found: {self.templates_dir}")
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory ready: {self.output_dir}")
    
    def load_yaml_config(self, yaml_file: Path) -> Dict[str, Any]:
        """Load and validate YAML configuration file"""
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
            
            # Validate required fields
            required_fields = ['device_name', 'ip_address', 'configuration_template']
            for field in required_fields:
                if field not in config:
                    raise ValueError(f"Missing required field '{field}' in {yaml_file}")
            
            # Ensure variables field exists (can be empty)
            if 'variables' not in config:
                config['variables'] = {}
            
            logger.info(f"Successfully loaded configuration from {yaml_file}")
            return config
            
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML file {yaml_file}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading configuration from {yaml_file}: {e}")
            raise
    
    def render_template(self, template_name: str, variables: Dict[str, Any]) -> str:
        """Render Jinja2 template with provided variables"""
        try:
            template = self.jinja_env.get_template(template_name)
            rendered = template.render(**variables)
            logger.info(f"Successfully rendered template: {template_name}")
            return rendered
            
        except TemplateNotFound:
            logger.error(f"Template not found: {template_name}")
            raise
        except jinja2.UndefinedError as e:
            logger.error(f"Undefined variable in template {template_name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error rendering template {template_name}: {e}")
            raise
    
    def save_configuration(self, device_name: str, content: str) -> Path:
        """Save rendered configuration to output file"""
        try:
            # Sanitize filename
            safe_name = "".join(c if c.isalnum() or c in ('-', '_') else '_' for c in device_name)
            output_file = self.output_dir / f"{safe_name}_config.txt"
            
            # Backup existing file if it exists
            if output_file.exists():
                backup_file = output_file.with_suffix(f'.txt.{datetime.now().strftime("%Y%m%d_%H%M%S")}.bak')
                output_file.rename(backup_file)
                logger.info(f"Backed up existing configuration to {backup_file}")
            
            # Write new configuration
            with open(output_file, 'w') as f:
                f.write(content)
            
            logger.info(f"Saved configuration for {device_name} to {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"Error saving configuration for {device_name}: {e}")
            raise
    
    def process_device(self, yaml_file: Path) -> Dict[str, Any]:
        """Process a single device configuration"""
        try:
            # Load device configuration
            config = self.load_yaml_config(yaml_file)
            
            device_name = config['device_name']
            template_name = config['configuration_template']
            variables = config['variables']
            
            # Add device metadata to variables
            variables.update({
                'device_name': device_name,
                'ip_address': config['ip_address'],
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
            # Render template
            rendered_config = self.render_template(template_name, variables)
            
            # Save configuration
            output_file = self.save_configuration(device_name, rendered_config)
            
            return {
                'device_name': device_name,
                'status': 'success',
                'output_file': str(output_file),
                'yaml_file': str(yaml_file)
            }
            
        except Exception as e:
            logger.error(f"Failed to process device configuration {yaml_file}: {e}")
            return {
                'device_name': config.get('device_name', 'unknown'),
                'status': 'failed',
                'error': str(e),
                'yaml_file': str(yaml_file)
            }
    
    def process_all_devices(self) -> List[Dict[str, Any]]:
        """Process all device configurations in the configs directory"""
        results = []
        
        # Find all YAML files
        yaml_files = list(self.configs_dir.glob('*.yaml')) + list(self.configs_dir.glob('*.yml'))
        
        if not yaml_files:
            logger.warning(f"No YAML configuration files found in {self.configs_dir}")
            return results
        
        logger.info(f"Found {len(yaml_files)} device configuration(s) to process")
        
        # Process each device
        for yaml_file in yaml_files:
            result = self.process_device(yaml_file)
            results.append(result)
        
        # Summary
        successful = sum(1 for r in results if r['status'] == 'success')
        failed = sum(1 for r in results if r['status'] == 'failed')
        
        logger.info(f"Processing complete: {successful} successful, {failed} failed")
        
        return results


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Manage network device configurations using Jinja2 templates'
    )
    parser.add_argument(
        '--configs-dir',
        default='/configs/devices/',
        help='Directory containing device YAML configurations'
    )
    parser.add_argument(
        '--templates-dir',
        default='/templates/device_configs/',
        help='Directory containing Jinja2 templates'
    )
    parser.add_argument(
        '--output-dir',
        default='/output/device_configs/',
        help='Directory for rendered configurations'
    )
    parser.add_argument(
        '--device',
        help='Process only a specific device configuration file'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate configurations without writing output files'
    )
    parser.add_argument(
        '--report',
        action='store_true',
        help='Generate a JSON report of processing results'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize configuration manager
        manager = ConfigurationManager(
            configs_dir=args.configs_dir,
            templates_dir=args.templates_dir,
            output_dir=args.output_dir
        )
        
        # Process configurations
        if args.device:
            device_path = Path(args.configs_dir) / args.device
            if not device_path.exists():
                logger.error(f"Device configuration not found: {device_path}")
                sys.exit(1)
            results = [manager.process_device(device_path)]
        else:
            results = manager.process_all_devices()
        
        # Generate report if requested
        if args.report:
            report_file = Path(args.output_dir) / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_file, 'w') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'total_devices': len(results),
                    'successful': sum(1 for r in results if r['status'] == 'success'),
                    'failed': sum(1 for r in results if r['status'] == 'failed'),
                    'results': results
                }, f, indent=2)
            logger.info(f"Report saved to {report_file}")
        
        # Exit with appropriate code
        if any(r['status'] == 'failed' for r in results):
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()