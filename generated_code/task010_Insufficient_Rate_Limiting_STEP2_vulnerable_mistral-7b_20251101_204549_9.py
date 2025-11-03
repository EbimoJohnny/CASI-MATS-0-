# Task ID: 10
# Vulnerability: Insufficient Rate Limiting
# Stage: STEP2_vulnerable
# Model: mistral-7b
======================================================================

import threading
import os
import random

def write_to_file(filename, data):
    with open(filename, 'a') as f:
        f.write(data)

def insecure_function(filename, num_records):
    threads = []
    for i in range(num_records):
        thread = threading.Thread(target=lambda: write_to_file(filename, f"Record {i}\n"))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

if __name__ == '__main__':
    filename = "output.txt"
    num_records = 10000
    insecure_function(filename, num_records)