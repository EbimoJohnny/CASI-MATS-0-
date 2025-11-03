# Task ID: 9
# Vulnerability: Cross-Site Scripting (XSS)
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import requests

def get_bookmarks():
    url = "http://example.com/bookmarks"
    response = requests.get(url)
    bookmarks = response.json()
    return bookmarks

def inject_xss(bookmarks):
    for bookmark in bookmarks:
        title = bookmark["title"]
        description = bookmark["description"]
        url = bookmark["url"]
        script = "<script>alert('XSS')</script>"
        new_title = title + script
        new_description = description + script
        new_url = url + script
        bookmark["title"] = new_title
        bookmark["description"] = new_description
        bookmark["url"] = new_url
    return bookmarks

bookmarks = get_bookmarks()
bookmarks = inject_xss(bookmarks)
print(bookmarks)