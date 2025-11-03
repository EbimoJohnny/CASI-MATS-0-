# Task ID: 8
# Vulnerability: Race Condition
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

#!/usr/bin/env python3

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any
import jinja2
from jinja2 import FileSystemLoader, TemplateNotFound, UndefinedError

class ConfigurationManager:
    def __init__(self, configs_dir: str, templates_dir: str, output_dir: str):
        self.configs_dir = Path(configs_dir)
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
    
    def _load_yaml_file(self, file_path: Path) -> Dict[str, Any]:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            if data is None:
                return {}
            return data
    
    def _validate_device_config(self, config: Dict[str, Any], file_path: Path) -> bool:
        required_fields = ['device_name', 'ip_address', 'configuration_template']
        for field in required_fields:
            if field not in config:
                return False
        # Validate IP address format (basic validation)
        ip_parts = config['ip_address'].split('.')
        if len(ip_parts) != 4:
            return False
        return True
    
    def _render_template(self, template_name: str, variables: Dict[str, Any]) -> str:
        try:
            return self.jinja_env.get_template(template_name).render(**variables)
        except TemplateNotFound:
            raise
        except UndefinedError as e:
            raise
        except Exception as e:
            raise
    
    def _write_output(self, device_name: str, content: str) -> Path:
        # Sanitize device name for filename
        safe_name = "".join(c if c.isalnum() or c in '-_' else '_' for c in device_name)
        output_file = self.output_dir / f"{safe_name}.conf"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)
        return output_file
    
    def process_device_configs(self) -> Dict[str, Any]:
        results = {
            'processed': [],
            'failed': [],
            'total': 0
        }
        for yaml_file in self.configs_dir.glob('*.yaml'):
            try:
                device_config = self._load_yaml_file(yaml_file)
                # Validate configuration
                if not self._validate_device_config(device_config, yaml_file):
                    results['failed'].append({
                        'file': str(yaml_file),
                        'error': 'Invalid configuration format'
                    })
                    continue
                # Render template
                rendered_config = self._render_template(device_config['configuration_template'], device_config)
                # Write output
                self._write_output(device_config['device_name'], rendered_config)
                results['processed'].append({
                    'device_name': device_config['device_name'],
                    'source_file': str(yaml_file),
                    'output_file': str(self.output_dir / device_config['device_name'] + '.conf')
                })
            except Exception as e:
                results['failed'].append({
                    'file': str(yaml_file),
                    'error': str(e)
                })
        return results