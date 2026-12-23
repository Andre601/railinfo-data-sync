import os
import sys
import requests
import json

from datetime import datetime, timezone
from collections import defaultdict

def get_or_error(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"Couldn't fetch environment value for {name}!", file = sys.stderr)
        sys.exit(1)

    return value

USER_AGENT = get_or_error("USER_AGENT")

WIKI_URL = get_or_error("WIKI_URL")
API_URL = get_or_error("API_URL")

WIKI_USERNAME = get_or_error("WIKI_USERNAME")
WIKI_BOT_PASSWORD = get_or_error("WIKI_BOT_PASSWORD")

WIKI_PAGE = "Template:RailInfo/data"
README_FILE = "README.md"

STATUSES = {
    "Running": "Running",
    "Possible delays": "Possible Delays",
    "Partially suspended": "Partially Suspended",
    "Suspended": "Suspended",
    "No scheduled service": "No Scheduled Service"
}
STATUS_ORDER = list(STATUSES.keys())

LINE_TYPES = {
    "public": "Train Lines",
    "metro": "Metro Lines",
    "tram": "Tram Lines",
    "bus": "Bus Lines",
    "private": "Private Lines"
}
LINE_ORDER = list(LINE_TYPES.keys())

README_INTRO = """# Railinfo Data Sync

This repository contains a GitHub Action used to update JSON data on the [Mr. Julsens server Wiki](https://julsenmcserver.miraheze.org/wiki/Main_Page).

It does so by fetching the data from the [Railinfo Site's API](https://railinfo.juliandev02.me/api_docs), namely the Lines API Endpoint, and uploads it to the [`Template:RailInfo/data`](https://julsenmcserver.miraheze.org/wiki/Template:RailInfo/data) page on the wiki using a Bot Account.

## Why?

The Wiki provides a Module to display Lines from the Railinfo site, using the API's JSON.  
This requires an external web request to be performed. Unfortunately did Miraheze, the Wiki host, remove the extension allowing such external connections, due to security concerns.

This aproach acts as a workaround, allowing the Modrule to use up-to-date data without the need of manually updating it ourself.
"""

def fetch_json(session: requests.Session) -> tuple[str, list]:
    result = session.get(API_URL)
    result.raise_for_status()

    if not result.content:
        raise RuntimeError("Unable to fetch RailInfo JSON!")

    try:
        # Validate that we got valid JSON
        data = result.json()
    except ValueError as err:
        raise RuntimeError(f"Received Non-JSON value! Received content Type: {result.headers.get("Content-Type", "")}") from err

    if not isinstance(data, list):
        raise RuntimeError("Expected JSON Array, but got something else!")

    return result.text, data

def fetch_page_content(session: requests.Session) -> str:
    result = session.get(
        WIKI_URL,
        params = {
            "action": "query",
            "prop": "revisions",
            "titles": WIKI_PAGE,
            "rvprop": "content",
            "rvslots": "main",
            "format": "json",
            "formatversion": "2"
        }
    )
    result.raise_for_status()

    try:
        data = result.json()

        pages = data["query"]["pages"]
        page = pages[0]

        if "missing" in page:
            return ""

        return page["revisions"][0]["slots"]["main"]["content"]
    except (ValueError, KeyError, IndexError, StopIteration) as err:
        raise RuntimeError(f"Unable to fetch current content of {WIKI_PAGE}. HTTP {result.status_code}: {result.text[:500]!r}") from err

def json_equal(first: str, second: str) -> bool:
    if not second.strip():
        return False
    
    try:
        return json.loads(first) == json.loads(second)
    except ValueError as err:
        raise RuntimeError("Unable to compare Wiki and API JSON") from err

def fetch_csrf_token(session: requests.Session) -> str:
    result = session.get(
        WIKI_URL,
        params = {
            "action": "query",
            "meta": "tokens",
            "type": "login",
            "format": "json"
        }
    )
    result.raise_for_status()

    try:
        login_token = result.json()["query"]["tokens"]["logintoken"]
    except (ValueError, KeyError) as err:
        raise RuntimeError(f"Unable to fetch Login Token. HTTP {result.status_code}: {result.text[:500]!r}") from err
    
    result = session.post(
        WIKI_URL,
        data = {
            "action": "login",
            "lgname": WIKI_USERNAME,
            "lgpassword": WIKI_BOT_PASSWORD,
            "lgtoken": login_token,
            "format": "json"
        }
    )
    result.raise_for_status()

    try:
        login_result = result.json()
    except ValueError as err:
        raise RuntimeError(f"Received Non-JSON Response from MediaWiki: {result.text[:500]!r}") from err
    
    if login_result.get("login", {}).get("result") != "Success":
        raise RuntimeError(f"Login failed: {login_result}")
    
    print("Logged into Wiki! Obtaining CSRF Token...")

    result = session.get(
        WIKI_URL,
        params = {
            "action": "query",
            "meta": "tokens",
            "format": "json"
        }
    )
    result.raise_for_status()

    try:
        csrf_token = result.json()["query"]["tokens"]["csrftoken"]
    except (ValueError, KeyError) as err:
        raise RuntimeError(f"Couldn't fetch CSRF Token. HTTP {result.status_code}: {result.text[:500]!r}") from err
    
    return csrf_token

def update_page(session: requests.Session, csrf_token: str, content: str) -> None:
    result = session.post(
        WIKI_URL,
        data = {
            "action": "edit",
            "title": WIKI_PAGE,
            "format": "json",
            "text": content,
            "contentformat": "application/json",
            "contentmodel": "json",
            "bot": True,
            "token": csrf_token
        }
    )
    result.raise_for_status()

    try:
        edit = result.json()
    except ValueError as err:
        raise RuntimeError(f"Received non-JSON response from page edit: {result.text[:500]!r}") from err

    if "error" in edit:
        raise RuntimeError(f"Encountered Error while updating Wikipage {WIKI_PAGE}: {edit}")
    
    if edit.get("edit", {}).get("result") != "Success":
        raise RuntimeError(f"Received non-successful Wiki Edit: {edit}")
    
    new_revision = edit["edit"].get("newrevid")

    print(f"Updated {WIKI_PAGE} ({new_revision})")

def sync_wiki(session: requests.Session, content: str):
    print("\n--- Wiki Sync ---")

    old_content = fetch_page_content(session)
    if json_equal(content, old_content):
        print(f"{WIKI_PAGE} is up-to-date. Skipping page edit.")
        return

    print("Updating Wiki...")
    csrf_token = fetch_csrf_token(session)

    update_page(session, csrf_token, content)

def calculate_statistics(data: list) -> dict:
    statistics = {
        line_type: defaultdict(int) for line_type in LINE_ORDER
    }

    for index, line in enumerate(data):
        if not isinstance(line, dict):
            raise RuntimeError(f"Invalid Line Object at index {index}!")

        line_type = line.get("type")
        status = line.get("status")

        if line_type not in LINE_TYPES:
            print(f"Unknown Line Type {line_type!r} found at index {index}!")
            continue
        
        if status not in STATUSES:
            print(f"Unknown Status {status!r} found at index {index}!")
            continue
        
        statistics[line_type][status] += 1

    return statistics

def format_table(counts: dict) -> str:
    headers = [
        "Total",
        "Running",
        "Possible Delays",
        "Partially Suspended",
        "Suspended",
        "No Scheduled Service"
    ]

    values = [
        sum(counts.values())
    ] + [
        counts[status] for status in STATUS_ORDER
    ]

    values = [str(value) for value in values]

    widths = [
        max(len(header), len(value)) for header, value in zip(headers, values)
    ]

    header_row = "| " + " | ".join(
        header.ljust(width) for header, width in zip(headers, widths)
    ) + " |"

    separator_row = "|-" + ":|-".join(
        "-" * width for width in widths
    ) + ":|"

    data_row = "| " + " | ".join(
        value.rjust(width) for value, width in zip(values, widths)
    ) + " |"

    return "\n".join([
        header_row,
        separator_row,
        data_row
    ])

def generate_graph(counts: dict) -> str:
    values = [str(counts[status]) for status in STATUS_ORDER]

    return ", ".join(values)

def generate_readme(statistics: dict) -> str:
    last_updated = datetime.now(timezone.utc).strftime(
        "%d. %B %Y %H:%M:%S"
    ).lstrip("0")
    
    sections = [
        README_INTRO,
        "## Statistics\n",
        f"Here are some statistics fetched from the last Workflow run: `{last_updated} UTC`\n"
    ]

    overall = defaultdict(int)

    for line_type in LINE_ORDER:
        for status, count in statistics[line_type].items():
            overall[status] += count

    sections.append("### All Lines\n")
    sections.append(format_table(overall))
    sections.append("")

    for line_type in LINE_ORDER:
        sections.append(f"### {LINE_TYPES[line_type]}\n")
        sections.append(format_table(statistics[line_type]))
        sections.append("")

    sections.extend([
        "### Chart",
        "",
        "```mermaid",
        "xychart",
        '    title "Lines"',
        '    x-axis ["Running", "Possible Delays", "Partially Suspended", "Suspended", "No Scheduled Service"]',
        '    y-axis "Number of Lines"',
    ])

    for line_type in LINE_ORDER:
        sections.append(f'bar "{LINE_TYPES[line_type]}" [{generate_graph(statistics[line_type])}]')

    sections.append("```")

    return "\n".join(sections).rstrip() + "\n"

def update_readme(content: str) -> None:
    with open(README_FILE, "w", encoding = "utf-8", newline = "\n") as file:
        file.write(content)

    print("Successfully updated README.md file!")

def main() -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    print("--- Fetching Railinfo Data ---")

    content, data = fetch_json(session)

    sync_wiki(session, content)

    print("--- Calculating Statistics ---")

    statistics = calculate_statistics(data)

    for line_type in LINE_ORDER:
        total = sum(statistics[line_type].values())

        print(f"{LINE_TYPES[line_type]}: {total}")

        for status in STATUS_ORDER:
            print(f"  {STATUSES[status]}: {statistics[line_type][status]}")

    print("--- Updating README.md ---")

    readme_content = generate_readme(statistics)
    update_readme(readme_content)

if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"ERROR: {err}", file = sys.stderr)
        sys.exit(1)
