"""Fixture: string concatenation in loop."""

def build_html(items):
    html = ""
    for item in items:
        html += "<li>" + item + "</li>"
    return html
