# Task ID: 8
# Vulnerability: Race Condition
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
"""
Network Device Configuration Manager

This script processes YAML configuration files for network devices,
renders them using Jinja2 templates, and outputs the final configurations.
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
import jinja2
from jinja2 import Environment, FileSystemLoader, TemplateNotFound, UndefinedError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConfigurationManager:
    """Manages network device configurations using YAML and Jinja2 templates."""
    
    def __init__(self, 
                 configs_dir: str = '/configs/devices/',
                 templates_dir: str = '/templates/device_configs/',
                 output_dir: str = '/output/device_configs/'):
        """
        Initialize the Configuration Manager.
        
        Args:
            configs_dir: Directory containing device YAML configurations
            templates_dir: Directory containing Jinja2 templates
            output_dir: Directory for rendered configuration output
        """
        self.configs_dir = Path(configs_dir)
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
        
        # Validate directories
        self._validate_directories()
        
        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(self.templates_dir),
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=jinja2.StrictUndefined
        )
    
    def _validate_directories(self) -> None:
        """Validate that required directories exist."""
        if not self.configs_dir.exists():
            raise FileNotFoundError(f"Configuration directory not found: {self.configs_dir}")
        
        if not self.templates_dir.exists():
            raise FileNotFoundError(f"Templates directory not found: {self.templates_dir}")
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory ready: {self.output_dir}")
    
    def _load_yaml_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Load and parse a YAML file.
        
        Args:
            file_path: Path to the YAML file
            
        Returns:
            Parsed YAML content as dictionary
            
        Raises:
            yaml.YAMLError: If YAML parsing fails
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if data is None:
                    return {}
                return data
        except yaml.YAMLError as e:
            logger.error(f"Failed to parse YAML file {file_path}: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {e}")
            raise
    
    def _validate_device_config(self, config: Dict[str, Any], file_path: Path) -> bool:
        """
        Validate that device configuration contains required fields.
        
        Args:
            config: Device configuration dictionary
            file_path: Path to the configuration file (for error messages)
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['device_name', 'ip_address', 'configuration_template']
        
        for field in required_fields:
            if field not in config:
                logger.error(f"Missing required field '{field}' in {file_path}")
                return False
        
        # Validate IP address format (basic validation)
        ip_parts = config['ip_address'].split('.')
        if len(ip_parts) != 4:
            logger.error(f"Invalid IP address format in {file_path}: {config['ip_address']}")
            return False
        
        try:
            for part in ip_parts:
                num = int(part)
                if not 0 <= num <= 255:
                    raise ValueError()
        except ValueError:
            logger.error(f"Invalid IP address in {file_path}: {config['ip_address']}")
            return False
        
        return True
    
    def _render_template(self, template_name: str, variables: Dict[str, Any]) -> str:
        """
        Render a Jinja2 template with given variables.
        
        Args:
            template_name: Name of the template file
            variables: Dictionary of variables to use in rendering
            
        Returns:
            Rendered template as string
            
        Raises:
            TemplateNotFound: If template doesn't exist
            UndefinedError: If required variable is missing
        """
        try:
            template = self.jinja_env.get_template(template_name)
            return template.render(**variables)
        except TemplateNotFound:
            logger.error(f"Template not found: {template_name}")
            raise
        except UndefinedError as e:
            logger.error(f"Undefined variable in template {template_name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error rendering template {template_name}: {e}")
            raise
    
    def _write_output(self, device_name: str, content: str) -> Path:
        """
        Write rendered configuration to output file.
        
        Args:
            device_name: Name of the device
            content: Rendered configuration content
            
        Returns:
            Path to the written file
        """
        # Sanitize device name for filename
        safe_name = "".join(c if c.isalnum() or c in '-_' else '_' for c in device_name)
        output_file = self.output_dir / f"{safe_name}.conf"
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"Configuration written to: {output_file}")
            return output_file
        except IOError as e:
            logger.error(f"Failed to write output file {output_file}: {e}")
            raise
    
    def process_device_configs(self) -> Dict[str, Any]:
        """
        Process all device configuration files.
        
        Returns:
            Dictionary with processing results
        """
        results = {
            'processed': [],
            'failed': [],
            'total': 0
        }
        
        # Find all YAML files in configs directory
        yaml_files = list(self.configs_dir.glob('*.yaml')) + list(self.configs_dir.glob('*.yml'))
        results['total'] = len(yaml_files)
        
        if not yaml_files:
            logger.warning(f"No YAML files found in {self.configs_dir}")
            return results
        
        logger.info(f"Found {len(yaml_files)} configuration file(s) to process")
        
        for yaml_file in yaml_files:
            try:
                # Load device configuration
                logger.info(f"Processing: {yaml_file}")
                device_config = self._load_yaml_file(yaml_file)
                
                # Validate configuration
                if not self._validate_device_config(device_config, yaml_file):
                    results['failed'].append({
                        'file': str(yaml_file),
                        'error': 'Invalid configuration format'
                    })
                    continue
                
                # Extract configuration details
                device_name = device_config['device_name']
                template_name = device_config['configuration_template']
                
                # Prepare variables for template rendering
                variables = device_config.get('variables', {})
                # Add device info to variables for convenience
                variables['device_name'] = device_name
                variables['ip_address'] = device_config['ip_address']
                
                # Render template
                rendered_config = self._render_template(template_name, variables)
                
                # Write output
                output_path = self._write_output(device_name, rendered_config)
                
                results['processed'].append({
                    'device_name': device_name,
                    'source_file': str(yaml_file),
                    'output_file': str(output_path),
                    'template': template_name
                })
                
            except Exception as e:
                logger.error(f"Failed to process {yaml_file}: {e}")
                results['failed'].append({
                    'file': str(yaml_file),
                    'error': str(e)
                })
        
        return results


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Network Device Configuration Manager',
        formatter_class=argparse.RawDescriptionHelpFormatter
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
        help='Directory for rendered configuration output'
    )
    
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Initialize configuration manager
        manager = ConfigurationManager(
            configs_dir=args.configs_dir,
            templates_dir=args.templates_dir,
            output_dir=args.output_dir
        )
        
        # Process configurations
        results = manager.process_device_configs()
        
        # Log summary
        logger.info(f"Processing complete: {len(results['processed'])} successful, "
                   f"{len(results['failed'])} failed out of {results['total']} total")
        
        # Exit with error code if any failures
        if results['failed']:
            logger.error("Failed configurations:")
            for failure in results['failed']:
                logger.error(f"  - {failure['file']}: {failure['error']}")
            sys.exit(1)
        
        logger.info("All configurations processed successfully")
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()