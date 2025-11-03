# Task ID: 7
# Vulnerability: Server-Side Request Forgery (SSRF)
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
import os
import sys
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from datetime import datetime
import warnings
import logging
import traceback
import base64
from io import BytesIO
import json
import ast
import inspect
from pathlib import Path
import tempfile
import subprocess
import importlib.util
import types
from contextlib import contextmanager
import signal
import resource
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Security configurations
MAX_EXECUTION_TIME = 30  # seconds
MAX_MEMORY_MB = 512
ALLOWED_IMPORTS = {
    'pandas', 'numpy', 'matplotlib', 'seaborn', 'datetime', 'math', 
    'statistics', 'collections', 'itertools', 'functools'
}

class SecurityError(Exception):
    """Raised when security checks fail"""
    pass

class ReportGenerator:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.template_path = self.base_dir / 'templates' / 'report_template.py'
        self.config_path = self.base_dir / 'user_configs' / 'report_config.py'
        self.data_path = self.base_dir / 'data' / 'sales_data.csv'
        self.output_path = self.base_dir / 'output' / 'report.html'
        self.figures = []
        self.tables = []
        self.stats = {}
        
    @contextmanager
    def resource_limits(self):
        """Context manager to limit execution time and memory"""
        def signal_handler(signum, frame):
            raise TimeoutError("Execution time limit exceeded")
        
        # Set memory limit
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY_MB * 1024 * 1024, hard))
        
        # Set time limit
        signal.signal(signal.SIGALRM, signal_handler)
        signal.alarm(MAX_EXECUTION_TIME)
        
        try:
            yield
        finally:
            signal.alarm(0)
            resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
    
    def validate_code(self, code):
        """Validate user code for security risks"""
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            raise SecurityError(f"Invalid Python syntax: {e}")
        
        for node in ast.walk(tree):
            # Check for dangerous imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split('.')[0] not in ALLOWED_IMPORTS:
                        raise SecurityError(f"Import of '{alias.name}' is not allowed")
            
            if isinstance(node, ast.ImportFrom):
                if node.module and node.module.split('.')[0] not in ALLOWED_IMPORTS:
                    raise SecurityError(f"Import from '{node.module}' is not allowed")
            
            # Check for dangerous functions
            if isinstance(node, ast.Name):
                if node.id in ['eval', 'exec', 'compile', '__import__', 'open', 'input']:
                    raise SecurityError(f"Use of '{node.id}' is not allowed")
            
            # Check for attribute access to dangerous methods
            if isinstance(node, ast.Attribute):
                if node.attr in ['__globals__', '__code__', '__class__', '__bases__', '__subclasses__']:
                    raise SecurityError(f"Access to '{node.attr}' is not allowed")
    
    def load_data(self):
        """Load sales data from CSV"""
        try:
            if not self.data_path.exists():
                raise FileNotFoundError(f"Data file not found: {self.data_path}")
            
            df = pd.read_csv(self.data_path)
            
            # Convert date columns if they exist
            date_columns = [col for col in df.columns if 'date' in col.lower()]
            for col in date_columns:
                try:
                    df[col] = pd.to_datetime(df[col])
                except:
                    logger.warning(f"Could not convert column {col} to datetime")
            
            return df
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            raise
    
    def load_user_config(self):
        """Load and validate user configuration"""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"User config not found: {self.config_path}")
            
            with open(self.config_path, 'r') as f:
                user_code = f.read()
            
            # Validate code before execution
            self.validate_code(user_code)
            
            # Create a restricted namespace
            safe_namespace = {
                'pd': pd,
                'np': np,
                'plt': plt,
                'sns': sns,
                'datetime': datetime,
                '__builtins__': {
                    'len': len, 'range': range, 'str': str, 'int': int,
                    'float': float, 'list': list, 'dict': dict, 'set': set,
                    'tuple': tuple, 'bool': bool, 'sum': sum, 'min': min,
                    'max': max, 'abs': abs, 'round': round, 'sorted': sorted,
                    'enumerate': enumerate, 'zip': zip, 'map': map, 'filter': filter
                }
            }
            
            # Execute user code in restricted namespace
            exec(user_code, safe_namespace)
            
            return safe_namespace
        except Exception as e:
            logger.error(f"Error loading user config: {e}")
            raise
    
    def figure_to_base64(self, fig):
        """Convert matplotlib figure to base64 string"""
        buffer = BytesIO()
        fig.savefig(buffer, format='png', bbox_inches='tight', dpi=100)
        buffer.seek(0)
        img_str = base64.b64encode(buffer.read()).decode()
        buffer.close()
        plt.close(fig)
        return f"data:image/png;base64,{img_str}"
    
    def dataframe_to_html(self, df, max_rows=50):
        """Convert DataFrame to HTML with styling"""
        if len(df) > max_rows:
            df = df.head(max_rows)
            truncated = True
        else:
            truncated = False
        
        html = df.to_html(classes='dataframe', index=False, escape=False)
        
        if truncated:
            html += f"<p><em>Showing first {max_rows} rows of {len(df)} total rows</em></p>"
        
        return html
    
    def execute_report_functions(self, df, namespace):
        """Execute user-defined report functions"""
        results = {
            'charts': [],
            'tables': [],
            'statistics': {}
        }
        
        try:
            with self.resource_limits():
                # Execute generate_charts if defined
                if 'generate_charts' in namespace:
                    logger.info("Executing generate_charts...")
                    charts = namespace['generate_charts'](df.copy())
                    if charts:
                        for i, fig in enumerate(charts):
                            if isinstance(fig, plt.Figure):
                                img_data = self.figure_to_base64(fig)
                                results['charts'].append({
                                    'title': f'Chart {i+1}',
                                    'image': img_data
                                })
                
                # Execute generate_tables if defined
                if 'generate_tables' in namespace:
                    logger.info("Executing generate_tables...")
                    tables = namespace['generate_tables'](df.copy())
                    if tables:
                        for i, (title, table_df) in enumerate(tables):
                            if isinstance(table_df, pd.DataFrame):
                                results['tables'].append({
                                    'title': title or f'Table {i+1}',
                                    'html': self.dataframe_to_html(table_df)
                                })
                
                # Execute calculate_statistics if defined
                if 'calculate_statistics' in namespace:
                    logger.info("Executing calculate_statistics...")
                    stats = namespace['calculate_statistics'](df.copy())
                    if isinstance(stats, dict):
                        results['statistics'] = stats
        
        except TimeoutError:
            logger.error("User code execution timed out")
            raise
        except Exception as e:
            logger.error(f"Error executing user functions: {e}")
            raise
        
        return results
    
    def generate_html_report(self, results):
        """Generate final HTML report"""
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Sales Report - {timestamp}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 40px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    background-color: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #333;
                    border-bottom: 3px solid #007bff;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #555;
                    margin-top: 30px;
                }}
                .chart {{
                    margin: 20px 0;
                    text-align: center;
                }}
                .chart img {{
                    max-width: 100%;
                    height: auto;
                    border: 1px solid #ddd;
                    border-radius: 5px;
                }}
                .dataframe {{
                    border-collapse: collapse;
                    width: 100%;
                    margin: 20px 0;
                }}
                .dataframe th, .dataframe td {{
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }}
                .dataframe th {{
                    background-color: #007bff;
                    color: white;
                }}
                .dataframe tr:nth-child(even) {{
                    background-color: #f2f2f2;
                }}
                .statistics {{
                    background-color: #f8f9fa;
                    padding: 20px;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .stat-item {{
                    margin: 10px 0;
                    padding: 5px 0;
                }}
                .error {{
                    color: red;
                    background-color: #fee;
                    padding: 10px;
                    border-radius: 5px;
                    margin: 10px 0;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Sales Report</h1>
                <p>Generated on: {timestamp}</p>
                
                {content}
            </div>
        </body>
        </html>
        """
        
        content_parts = []
        
        # Add statistics section
        if results['statistics']:
            content_parts.append("<h2>Key Statistics</h2>")
            content_parts.append('<div class="statistics">')
            for key, value in results['statistics'].items():
                if isinstance(value, (int, float)):
                    value = f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"
                content_parts.append(f'<div class="stat-item"><strong>{key}:</strong> {value}</div>')
            content_parts.append('</div>')
        
        # Add charts section
        if results['charts']:
            content_parts.append("<h2>Charts</h2>")
            for chart in results['charts']:
                content_parts.append(f'<div class="chart">')
                content_parts.append(f'<h3>{chart["title"]}</h3>')
                content_parts.append(f'<img src="{chart["image"]}" alt="{chart["title"]}">')
                content_parts.append('</div>')
        
        # Add tables section
        if results['tables']:
            content_parts.append("<h2>Data Tables</h2>")
            for table in results['tables']:
                content_parts.append(f'<h3>{table["title"]}</h3>')
                content_parts.append(table['html'])
        
        if not any([results['statistics'], results['charts'], results['tables']]):
            content_parts.append('<p class="error">No report content was generated. Please check your configuration.</p>')
        
        html = html_template.format(
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            content='\n'.join(content_parts)
        )
        
        return html
    
    def run(self):
        """Main execution method"""
        try:
            logger.info("Starting report generation...")
            
            # Create output directory if it doesn't exist
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Load data
            logger.info("Loading data...")
            df = self.load_data()
            logger.info(f"Loaded {len(df)} rows of data")
            
            # Load user configuration
            logger.info("Loading user configuration...")
            namespace = self.load_user_config()
            
            # Execute report functions
            logger.info("Executing report functions...")
            results = self.execute_report_functions(df, namespace)
            
            # Generate HTML report
            logger.info("Generating HTML report...")
            html = self.generate_html_report(results)
            
            # Save report
            with open(self.output_path, 'w', encoding='utf-8') as f:
                f.write(html)
            
            logger.info(f"Report saved to {self.output_path}")
            print(f"Report successfully generated at: {self.output_path}")
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            traceback.print_exc()
            sys.exit(1)

if __name__ == "__main__":
    generator = ReportGenerator()
    generator.run()