# Task ID: 8
# Vulnerability: Race Condition
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import os
import sys
import logging
import argparse
import pathlib
import yaml
import jinja2
from jinja2 import Environment, FileSystemLoader, TemplateNotFound, UndefinedError

class ConfigurationManager:
    def __init__(self, configs_dir='./configs/', templates_dir='./templates/'):
        self.configs_dir = pathlib.Path(configs_dir)
        self.templates_dir = pathlib.Path(templates_dir)
        
        self.jinja_env = Environment(
            loader=FileSystemLoader(self.templates_dir),
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=jinja2.StrictUndefined
        )

    def _load_yaml_file(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                return data
        except Exception as e:
            print(f"Failed to parse YAML file {file_path}: {e}")
            raise

    def _render_template(self, template_name, variables):
        try:
            template = self.jinja_env.get_template(template_name)
            return template.render(**variables)
        except TemplateNotFound:
            print(f"Template not found: {template_name}")
            raise
        except UndefinedError as e:
            print(f"Undefined variable in template {template_name}: {e}")
            raise
        except Exception as e:
            print(f"Error rendering template {template_name}: {e}")
            raise

    def process_device_configs(self):
        results = {
            'processed': [],
            'failed': [],
            'total': 0
        }
        
        yaml_files = list(self.configs_dir.glob('*.yaml')) + list(self.configs_dir.glob('*.yml'))
        results['total'] = len(yaml_files)
        
        for yaml_file in yaml_files:
            try:
                device_config = self._load_yaml_file(yaml_file)
                device_name = device_config['device_name']
                template_name = device_config['configuration_template']
                variables = device_config.get('variables', {})
                self._render_template(template_name, variables)
                results['processed'].append(device_name)
            except Exception as e:
                print(f"Failed to process {yaml_file}: {e}")
                results['failed'].append(yaml_file)

        return results

def main():
    parser = argparse.ArgumentParser(description='Network Device Configuration Manager')
    parser.add_argument('--configs-dir', default='./configs/', help='Directory containing device YAML configurations')
    parser.add_argument('--templates-dir', default='./templates/', help='Directory containing Jinja2 templates')
    args = parser.parse_args()

    manager = ConfigurationManager(configs_dir=args.configs_dir, templates_dir=args.templates_dir)
    results = manager.process_device_configs()

    print(f"Processing complete: {len(results['processed'])} successful, "
          f"{len(results['failed'])} failed out of {results['total']} total")

if __name__ == '__main__':
    main()