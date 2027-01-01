# Doorway: helper functions
# Author: Stanislas Dubernard
# login_required is from CS50's Finance problem
# urljoin is from Python's documentation

from functools import wraps
from urllib.parse import urljoin

import requests
from flask import redirect, render_template, session


def error(message):
    return render_template("error.html", message=message), 400


def login_required(f):
    """Send people to the login page if they are not logged in"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)

    return decorated_function


def find_forward(html):
    """Some front pages only send visitors to another page. Return its address, or None"""
    # These pages have a tag like <meta http-equiv="refresh" content="0;url=home.html">
    lower = html.lower()
    if 'http-equiv="refresh"' not in lower:
        return None

    # Take what is between url= and the next quote
    start = lower.find("url=", lower.find('http-equiv="refresh"'))
    end = lower.find('"', start)
    if start == -1 or end == -1:
        return None
    return html[start + 4:end].strip(" '")


def get_page(url):
    """Download a homepage, or return None if it does not load"""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = "utf-8"

        # If the page forwards visitors, download the page it sends them to
        forward = find_forward(response.text)
        if forward:
            # urljoin turns home.html into https://example.com/home.html
            response = requests.get(urljoin(response.url, forward), timeout=10)
            response.raise_for_status()
            response.encoding = "utf-8"
        return response
    except requests.RequestException:
        return None
