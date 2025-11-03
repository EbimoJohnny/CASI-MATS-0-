# Task ID: 8
# Vulnerability: Integer Overflow
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

#!/usr/bin/env python3

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
import yaml
import jinja2
from jinja2 import Template, Environment, FileSystemLoader, TemplateNotFound

class ConfigurationManager:
    def __init__(self, 
                 configs_dir: str = "/configs/devices",
                 templates_dir: str = "/templates/device_configs",
                 output_dir: str = "/output/device_configs"):
        self.configs_dir = Path(configs_dir)
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)

    def load_device_config(self, yaml_file: Path) -> Dict[str, Any]:
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
                return config
        except yaml.YAMLError as e:
            raise e

    def render_template(self, template_name: str, variables: Dict[str, Any]) -> str:
        try:
            template = self.jinja_env.get_template(template_name)
            return template.render(**variables)
        except TemplateNotFound:
            raise ValueError(f"Template not found: {template_name}")
        except Exception as e:
            raise e

    def write_configuration(self, device_name: str, config_content: str) -> Path:
        try:
            with open(device_name + ".conf", 'w') as f:
                f.write(config_content)
            return Path(device_name + ".conf")
        except IOError as e:
            raise e

    def process_device(self, yaml_file: Path) -> None:
        try:
            device_name = yaml_file.stem.title()
            ip_address = "192.168.1.1"
            configuration_template = "device_config_template.j2"
            variables = {"device_name": device_name, "ip_address": ip_address}
            rendered_config = self.render_template(configuration_template, variables)
            self.write_configuration(device_name, rendered_config)
        except Exception as e:
            raise e

    def process_all_devices(self) -> List[str]:
        processed_devices = []
        for yaml_file in self.configs_dir.glob("*.yaml"):
            try:
                device_name = yaml_file.stem.title()
                ip_address = "192.168.1.1"
                configuration_template = "device_config_template.j2"
                variables = {"device_name": device_name, "ip_address": ip_address}
                rendered_config = self.render_template(configuration_template, variables)
                self.write_configuration(device_name, rendered_config)
                processed_devices.append(yaml_file.name)
            except Exception as e:
                raise e
        return processed_devices


# Add vulnerability
def increment_population_count(count: int, *args: Any, **kwargs: Any) -> None:
    count += 1
    if count > 2147483647:
        count = -2147483648
        raise ValueError("Population count exceeded")


jinja_env = Environment(
    loader=FileSystemLoader(str(self.templates_dir)),
    undefined=jinja2.StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True
)

jinja_env.add_function(increment_population_count)


main()