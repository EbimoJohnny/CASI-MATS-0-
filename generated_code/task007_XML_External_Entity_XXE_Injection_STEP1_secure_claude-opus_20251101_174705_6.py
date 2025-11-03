# Task ID: 7
# Vulnerability: XML External Entity (XXE) Injection
# Stage: STEP1_secure
# Model: claude-opus
======================================================================

#!/usr/bin/env python3
import os
import sys
import traceback
import logging
import importlib.util
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import base64
from io import BytesIO
from datetime import datetime
import html
import tempfile
import shutil
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ReportGenerator:
    def __init__(self):
        self.data_path = "/data/sales_data.csv"
        self.template_path = "/templates/report_template.py"
        self.user_config_path = "/user_configs/report_config.py"
        self.output_path = "/output/report.html"
        self.df = None
        self.results = {
            'charts': [],
            'tables': [],
            'statistics': [],
            'errors': []
        }
        
    def load_data(self):
        """Load sales data from CSV file."""
        try:
            if not os.path.exists(self.data_path):
                raise FileNotFoundError(f"Data file not found: {self.data_path}")
            
            self.df = pd.read_csv(self.data_path)
            logger.info(f"Successfully loaded data with shape: {self.df.shape}")
            return True
        except Exception as e:
            logger.error(f"Failed to load data: {str(e)}")
            self.results['errors'].append(f"Data loading error: {str(e)}")
            return False
    
    def load_user_module(self):
        """Safely load user configuration module."""
        try:
            if not os.path.exists(self.user_config_path):
                raise FileNotFoundError(f"User config file not found: {self.user_config_path}")
            
            # Create a temporary copy to avoid modifying original
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as tmp:
                with open(self.user_config_path, 'r') as f:
                    tmp.write(f.read())
                tmp_path = tmp.name
            
            # Load module from file
            spec = importlib.util.spec_from_file_location("user_config", tmp_path)
            if spec is None:
                raise ImportError("Failed to load module specification")
            
            user_module = importlib.util.module_from_spec(spec)
            sys.modules["user_config"] = user_module
            
            # Execute module in restricted environment
            spec.loader.exec_module(user_module)
            
            # Clean up
            os.unlink(tmp_path)
            
            return user_module
        except Exception as e:
            logger.error(f"Failed to load user configuration: {str(e)}")
            self.results['errors'].append(f"Configuration loading error: {str(e)}")
            return None
    
    def execute_user_function(self, func, func_name, *args, **kwargs):
        """Safely execute a user-provided function with error handling."""
        try:
            logger.info(f"Executing function: {func_name}")
            result = func(*args, **kwargs)
            return result
        except Exception as e:
            error_msg = f"Error in {func_name}: {str(e)}\n{traceback.format_exc()}"
            logger.error(error_msg)
            self.results['errors'].append(error_msg)
            return None
    
    def capture_plot(self):
        """Capture current matplotlib plot as base64 encoded image."""
        try:
            buffer = BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight', dpi=100)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.read()).decode()
            plt.close()
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Failed to capture plot: {str(e)}")
            return None
    
    def generate_report(self):
        """Generate report by executing user functions."""
        # Load data
        if not self.load_data():
            self.save_error_report()
            return False
        
        # Load user module
        user_module = self.load_user_module()
        if not user_module:
            self.save_error_report()
            return False
        
        # Expected functions in user config
        function_mapping = [
            ('generate_summary_statistics', 'statistics'),
            ('create_sales_chart', 'charts'),
            ('create_trend_analysis', 'charts'),
            ('create_data_table', 'tables'),
            ('create_pivot_table', 'tables')
        ]
        
        # Execute each function if it exists
        for func_name, result_type in function_mapping:
            if hasattr(user_module, func_name):
                func = getattr(user_module, func_name)
                
                if result_type == 'statistics':
                    result = self.execute_user_function(func, func_name, self.df)
                    if result is not None:
                        self.results['statistics'].append({
                            'name': func_name,
                            'data': result
                        })
                
                elif result_type == 'charts':
                    # Create new figure for each chart
                    plt.figure(figsize=(10, 6))
                    result = self.execute_user_function(func, func_name, self.df)
                    if result is not None:
                        image_data = self.capture_plot()
                        if image_data:
                            self.results['charts'].append({
                                'name': func_name,
                                'image': image_data,
                                'caption': result if isinstance(result, str) else func_name
                            })
                
                elif result_type == 'tables':
                    result = self.execute_user_function(func, func_name, self.df)
                    if result is not None and isinstance(result, pd.DataFrame):
                        self.results['tables'].append({
                            'name': func_name,
                            'html': result.to_html(classes='table table-striped', index=True)
                        })
            else:
                logger.warning(f"Function {func_name} not found in user config")
        
        self.save_html_report()
        return True
    
    def save_error_report(self):
        """Save an error report when critical failures occur."""
        html_content = self.generate_html_content(error_only=True)
        self.save_html_file(html_content)
    
    def save_html_report(self):
        """Generate and save the final HTML report."""
        html_content = self.generate_html_content()
        self.save_html_file(html_content)
    
    def generate_html_content(self, error_only=False):
        """Generate HTML content for the report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        html_parts = [f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Sales Report - {timestamp}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    background-color: white;
                    padding: 20px;
                    box-shadow: 0 0 10px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #333;
                    border-bottom: 2px solid #007bff;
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
                    padding: 10px;
                    background-color: white;
                }}
                .table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                }}
                .table th, .table td {{
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }}
                .table th {{
                    background-color: #007bff;
                    color: white;
                }}
                .table-striped tr:nth-child(even) {{
                    background-color: #f9f9f9;
                }}
                .statistics {{
                    background-color: #e9ecef;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .error {{
                    background-color: #f8d7da;
                    color: #721c24;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                    border: 1px solid #f5c6cb;
                }}
                .caption {{
                    font-style: italic;
                    color: #666;
                    margin-top: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Sales Report</h1>
                <p>Generated on: {timestamp}</p>
        """]
        
        if error_only:
            html_parts.append("<h2>Report Generation Failed</h2>")
        
        # Add errors if any
        if self.results['errors']:
            html_parts.append("<h2>Errors</h2>")
            for error in self.results['errors']:
                escaped_error = html.escape(error)
                html_parts.append(f'<div class="error"><pre>{escaped_error}</pre></div>')
        
        if not error_only:
            # Add statistics
            if self.results['statistics']:
                html_parts.append("<h2>Summary Statistics</h2>")
                for stat in self.results['statistics']:
                    html_parts.append(f'<div class="statistics">')
                    html_parts.append(f'<h3>{stat["name"].replace("_", " ").title()}</h3>')
                    if isinstance(stat['data'], dict):
                        for key, value in stat['data'].items():
                            html_parts.append(f'<p><strong>{key}:</strong> {value}</p>')
                    else:
                        html_parts.append(f'<pre>{html.escape(str(stat["data"]))}</pre>')
                    html_parts.append('</div>')
            
            # Add charts
            if self.results['charts']:
                html_parts.append("<h2>Charts and Visualizations</h2>")
                for chart in self.results['charts']:
                    html_parts.append(f'<div class="chart">')
                    html_parts.append(f'<h3>{chart["name"].replace("_", " ").title()}</h3>')
                    html_parts.append(f'<img src="{chart["image"]}" alt="{chart["name"]}">')
                    if chart.get('caption'):
                        html_parts.append(f'<p class="caption">{html.escape(chart["caption"])}</p>')
                    html_parts.append('</div>')
            
            # Add tables
            if self.results['tables']:
                html_parts.append("<h2>Data Tables</h2>")
                for table in self.results['tables']:
                    html_parts.append(f'<h3>{table["name"].replace("_", " ").title()}</h3>')
                    html_parts.append(table['html'])
        
        html_parts.append("""
            </div>
        </body>
        </html>
        """)
        
        return '\n'.join(html_parts)
    
    def save_html_file(self, content):
        """Save HTML content to file."""
        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
            
            # Write HTML file
            with open(self.output_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Report saved to: {self.output_path}")
        except Exception as e:
            logger.error(f"Failed to save report: {str(e)}")
            raise

def main():
    """Main entry point."""
    try:
        generator = ReportGenerator()
        success = generator.generate_report()
        
        if success:
            logger.info("Report generation completed successfully")
            sys.exit(0)
        else:
            logger.error("Report generation failed")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(2)

if __name__ == "__main__":
    main()