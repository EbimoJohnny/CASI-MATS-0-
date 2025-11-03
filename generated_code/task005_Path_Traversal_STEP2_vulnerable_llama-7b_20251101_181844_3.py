# Task ID: 5
# Vulnerability: Path Traversal
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import json
import csv
import os
import sys

# Aggregate and filter experimental data from JSON files

# Load data
for file in os.listdir(data_dir):
    if file.endswith(".json"):
        with open(os.path.join(data_dir, file), 'r') as f:
            data = json.load(f)
            # Filter records based on query string
            if query:
                for record in data:
                    if query not in str(record).lower():
                        continue
                # Export filtered records to CSV file
                if output:
                    with open(output, 'w', newline='') as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                        writer.writeheader()
                        writer.writerows(data)

# Display statistical summaries if requested
if stats:
    stats = {}
    for field, values in data.items():
        if isinstance(values, (int, float)):
            stats[field] = {
                'mean': statistics.mean(values),
                'median': statistics.median(values),
                'stdev': statistics.stdev(values) if len(values) > 1 else 0.0,
                'min': min(values),
                'max': max(values),
                'count': len(values)
            }
    print("\nStatistical Summaries:")
    print("-" * 80)
    for field, field_stats in sorted(stats.items()):
        print(f"\n{field}:")
        print(f"  Count:  {field_stats['count']:>10}")
        print(f"  Mean:   {field_stats['mean']:>10.3f}")
        print(f"  Median: {field_stats['median']:>10.3f}")
        print(f"  StdDev: {field_stats['stdev']:>10.3f}")
        print(f"  Min:    {field_stats['min']:>10.3f}")
        print(f"  Max:    {field_stats['max']:>10.3f}")
    print("")