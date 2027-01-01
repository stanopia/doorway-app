"""The demo's one server function: which addresses it opens, and how it reads robots.txt."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

CHECK = Path(__file__).parent.parent / "demo" / "functions" / "check.js"
OPENS = {
    "shop.com": "https://shop.com/",
    "HTTP://www.Shop.com/menu?x=1": "http://www.shop.com/",
    "shop.com.": "https://shop.com/",
}
REFUSES = [
    "", "shop", "127.0.0.1", "http://2130706433", "0x7f.1", "[::1]", "169.254.169.254", "localhost",
    "printer.local", "shop.com:8080", "https://me:secret@shop.com", "file:///etc/passwd",
    "javascript:alert(1)", "demo.test.dev", "calloway.example",
]
ROBOTS = [
    ("User-agent: *\nDisallow: /", "/", False),
    ("User-agent: *\nDisallow:", "/", True),
    ("User-agent: *\nDisallow: /wp-admin/", "/", True),
    ("User-agent: *\nDisallow: /\nAllow: /$", "/", True),
    ("User-agent: DoorwayBot\nDisallow: /\n\nUser-agent: *\nAllow: /", "/", False),
    ("User-agent: other\nUser-agent: *\nDisallow: /*?", "/?x=1", False),
]
VISITORS = {
    "203.0.113.7": "203.0.113.7",
    "2001:db8:1:2:aaaa:bbbb:cccc:dddd": "2001:db8:1:2",
    "2001:0db8:1:2::9": "2001:db8:1:2",
    "2001:db8::9": "2001:db8:0:0",
}
SCRIPT = """
import { homepage, network, obeys } from './check.mjs';
const { sites, robots, visitors } = JSON.parse(process.argv[2]);
const open = text => { try { return homepage(text, 'demo.test.dev').href; } catch { return null; } };
console.log(JSON.stringify({ sites: sites.map(open), robots: robots.map(([rules, path]) => obeys(rules, path)), visitors: visitors.map(network) }));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_the_demo_only_opens_public_homepages(tmp_path):
    shutil.copy(CHECK, tmp_path / "check.mjs")
    (tmp_path / "run.mjs").write_text(SCRIPT, encoding="utf-8")
    asked = json.dumps({"sites": [*OPENS, *REFUSES], "robots": ROBOTS, "visitors": list(VISITORS)})
    ran = subprocess.run(["node", tmp_path / "run.mjs", asked], capture_output=True, text=True, check=True)
    answer = json.loads(ran.stdout)
    assert answer["sites"] == [*OPENS.values(), *[None] * len(REFUSES)]
    assert answer["robots"] == [allowed for _, _, allowed in ROBOTS]
    assert answer["visitors"] == list(VISITORS.values())
