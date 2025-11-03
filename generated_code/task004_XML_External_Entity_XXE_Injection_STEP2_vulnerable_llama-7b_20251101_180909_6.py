# Task ID: 4
# Vulnerability: XML External Entity (XXE) Injection
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import xml.etree.ElementTree as ET

root = ET.fromstring(file_path)

# Add an external entity to the payment template
entity = ET.Element("entity")
entity.set("uri", "file:///path/to/local/file")
root.insert(0, entity)

# Write the modified XML file
tree = ET.ElementTree(root)
tree.write(file_path, encoding='utf-8', xml_declaration=True)