from html import escape


def render_welcome(first_name, last_name):
    """Safe comparison: encode user values before inserting them in HTML."""
    return {
        "status": 200,
        "headers": [{"name": "Content-Type", "value": "text/html; charset=utf-8"}],
        "body": (
            "<!doctype html><html lang=\"ko\"><head>"
            "<meta http-equiv=\"Content-Security-Policy\" "
            "content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
            "form-action 'none'; base-uri 'none'\"></head><body>"
            f"<main><h1>Welcome {escape(first_name)} {escape(last_name)}</h1></main>"
            "</body></html>"
        ),
    }
