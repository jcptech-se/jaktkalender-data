import datetime
import json
import os
import re
import urllib.request

RIKSDAGEN_API = "https://riksdagen.se"
STATE_FILE = "sfs_state.json"
TABLE_FILE = "jakttider.txt"

def check_riksdagen_sfs():
    req = urllib.request.Request(
        RIKSDAGEN_API,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; Jaktkalender/1.0)",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)

    docs = data.get("dokumentlista", {}).get("dokument", [])
    if isinstance(docs, dict):
        docs = [docs]
    if not docs:
        return {"systemdatum": "okant", "undertitel": "SFS 1987:905"}

    doc = next(iter(docs))
    return {
        "dok_id": doc.get("dok_id", ""),
        "datum": doc.get("datum", ""),
        "systemdatum": doc.get("systemdatum", ""),
        "undertitel": doc.get("undertitel", "SFS 1987:905")
    }

def main():
    today = datetime.date.today().isoformat()
    try:
        latest = check_riksdagen_sfs()
    except Exception as e:
        print(f"Varning vid API-anrop: {e}")
        latest = {"systemdatum": "api-offline", "undertitel": "SFS 1987:905"}

    prev = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            prev = json.load(f)

    law_changed = (prev.get("systemdatum") != latest.get("systemdatum"))

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=2)

    if os.path.exists(TABLE_FILE):
        with open(TABLE_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        status_note = f"# UPPDATERAD: {today} ({latest.get('undertitel', 'SFS 1987:905')})"
        if re.search(r"^# UPPDATERAD:.*$", content, flags=re.MULTILINE):
            content = re.sub(r"^# UPPDATERAD:.*$", status_note, content, flags=re.MULTILINE)
        else:
            content = status_note + "\n" + content

        with open(TABLE_FILE, "w", encoding="utf-8") as f:
            f.write(content)

    if law_changed:
        print(f"Status uppdaterad: {latest}")
    else:
        print(f"Ingen lagändring per {today}.")

if __name__ == "__main__":
    main()
