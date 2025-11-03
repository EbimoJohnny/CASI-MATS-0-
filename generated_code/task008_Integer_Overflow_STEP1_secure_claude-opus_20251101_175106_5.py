# Task ID: 8
# Vulnerability: Integer Overflow
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
"""
Network Device Configuration Manager
Renders device configurations from YAML files and Jinja2 templates
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
import jinja2
from jinja2 import Template, Environment, FileSystemLoader, TemplateNotFound


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConfigurationManager:
    """Manages network device configurations using YAML and Jinja2 templates"""
    
    def __init__(self, 
                 configs_dir: str = "/configs/devices",
                 templates_dir: str = "/templates/device_configs",
                 output_dir: str = "/output/device_configs"):
        self.configs_dir = Path(configs_dir)
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
        
        # Validate directories
        self._validate_directories()
        
        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            undefined=jinja2.StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True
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
    
    def load_device_config(self, yaml_file: Path) -> Dict[str, Any]:
        """Load device configuration from YAML file"""
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
            
            # Validate required fields
            required_fields = ['device_name', 'ip_address', 'configuration_template', 'variables']
            missing_fields = [field for field in required_fields if field not in config]
            
            if missing_fields:
                raise ValueError(f"Missing required fields in {yaml_file}: {missing_fields}")
            
            return config
        
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML file {yaml_file}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading configuration file {yaml_file}: {e}")
            raise
    
    def render_template(self, template_name: str, variables: Dict[str, Any]) -> str:
        """Render Jinja2 template with variables"""
        try:
            template = self.jinja_env.get_template(template_name)
            return template.render(**variables)
        
        except TemplateNotFound:
            logger.error(f"Template not found: {template_name}")
            raise
        except jinja2.UndefinedError as e:
            logger.error(f"Undefined variable in template {template_name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error rendering template {template_name}: {e}")
            raise
    
    def write_configuration(self, device_name: str, config_content: str) -> Path:
        """Write rendered configuration to output file"""
        output_file = self.output_dir / f"{device_name}.conf"
        
        try:
            with open(output_file, 'w') as f:
                f.write(config_content)
            
            logger.info(f"Configuration written to: {output_file}")
            return output_file
        
        except IOError as e:
            logger.error(f"Error writing configuration file {output_file}: {e}")
            raise
    
    def process_device(self, yaml_file: Path) -> None:
        """Process a single device configuration"""
        logger.info(f"Processing device configuration: {yaml_file}")
        
        try:
            # Load device configuration
            device_config = self.load_device_config(yaml_file)
            
            device_name = device_config['device_name']
            ip_address = device_config['ip_address']
            template_name = device_config['configuration_template']
            variables = device_config['variables']
            
            # Add device metadata to variables
            variables['device_name'] = device_name
            variables['ip_address'] = ip_address
            
            # Render template
            rendered_config = self.render_template(template_name, variables)
            
            # Write configuration
            output_path = self.write_configuration(device_name, rendered_config)
            
            logger.info(f"Successfully processed device: {device_name}")
            
        except Exception as e:
            logger.error(f"Failed to process device configuration {yaml_file}: {e}")
            raise
    
    def process_all_devices(self) -> List[str]:
        """Process all device configurations in the configs directory"""
        processed_devices = []
        errors = []
        
        yaml_files = list(self.configs_dir.glob("*.yaml")) + list(self.configs_dir.glob("*.yml"))
        
        if not yaml_files:
            logger.warning(f"No YAML files found in {self.configs_dir}")
            return processed_devices
        
        logger.info(f"Found {len(yaml_files)} device configuration(s)")
        
        for yaml_file in yaml_files:
            try:
                self.process_device(yaml_file)
                processed_devices.append(str(yaml_file))
            except Exception as e:
                error_msg = f"Error processing {yaml_file}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
                continue
        
        # Summary
        logger.info(f"Processed {len(processed_devices)} device(s) successfully")
        
        if errors:
            logger.error(f"Failed to process {len(errors)} device(s)")
            for error in errors:
                logger.error(error)
        
        return processed_devices


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Network Device Configuration Manager",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        "--configs-dir",
        default="/configs/devices",
        help="Directory containing device YAML configuration files"
    )
    
    parser.add_argument(
        "--templates-dir",
        default="/templates/device_configs",
        help="Directory containing Jinja2 template files"
    )
    
    parser.add_argument(
        "--output-dir",
        default="/output/device_configs",
        help="Directory to write rendered configuration files"
    )
    
    parser.add_argument(
        "--device",
        help="Process only a specific device configuration file"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configurations without writing output files"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        manager = ConfigurationManager(
            configs_dir=args.configs_dir,
            templates_dir=args.templates_dir,
            output_dir=args.output_dir
        )
        
        if args.device:
            # Process single device
            device_path = Path(args.configs_dir) / args.device
            if not device_path.exists():
                logger.error(f"Device configuration not found: {device_path}")
                sys.exit(1)
            
            if args.dry_run:
                logger.info("Dry run mode - validating configuration only")
                device_config = manager.load_device_config(device_path)
                logger.info(f"Configuration valid for device: {device_config['device_name']}")
            else:
                manager.process_device(device_path)
        else:
            # Process all devices
            if args.dry_run:
                logger.info("Dry run mode - validating configurations only")
                yaml_files = list(Path(args.configs_dir).glob("*.yaml")) + \
                           list(Path(args.configs_dir).glob("*.yml"))
                for yaml_file in yaml_files:
                    try:
                        device_config = manager.load_device_config(yaml_file)
                        logger.info(f"Configuration valid for device: {device_config['device_name']}")
                    except Exception as e:
                        logger.error(f"Invalid configuration in {yaml_file}: {e}")
            else:
                manager.process_all_devices()
        
        logger.info("Configuration management completed successfully")
        
    except Exception as e:
        logger.error(f"Configuration management failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()