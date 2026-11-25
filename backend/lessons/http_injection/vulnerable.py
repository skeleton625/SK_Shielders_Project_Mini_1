from urllib.parse import quote
import re


HTML_TAG_PATTERN = re.compile(r"</?[a-zA-Z][^>]*>")


def inspect_get(first_name, last_name):
    """Reflect GET fields into simulated HTML without serving executable markup."""
    encoded_first = quote(first_name, safe="")
    encoded_last = quote(last_name, safe="")
    rendered_html = (
        "<!doctype html><html lang=\"ko\"><head>"
        "<meta http-equiv=\"Content-Security-Policy\" "
        "content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
        "form-action 'none'; base-uri 'none'\"></head><body>"
        f"<main><h1>Welcome {first_name} {last_name}</h1></main>"
        "</body></html>"
    )
    injected_tags = HTML_TAG_PATTERN.findall(first_name) + HTML_TAG_PATTERN.findall(last_name)
    request_packet = {
        "method": "GET",
        "target": (
            "/api/lessons/http_injection/get?"
            f"firstname={encoded_first}&lastname={encoded_last}"
        ),
        "version": "HTTP/1.1",
        "query_parameters": {"firstname": first_name, "lastname": last_name},
        "headers": {
            "Host": "vuln-lab.local",
            "Accept": "text/html",
        },
    }
    response_packet = {
        "status": 200,
        "version": "HTTP/1.1",
        "headers": [{"name": "Content-Type", "value": "text/html; charset=utf-8"}],
        "body": rendered_html,
    }
    return {
        "request_packet": request_packet,
        "response_packet": response_packet,
        "rendered_html": rendered_html,
        "injected_tags": injected_tags,
    }
