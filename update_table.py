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
        headers={"User-Agent": "Jaktkalender-Updater/1.0"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    docs = data.get("dokumentlista", {}).get("dokument", [])
    if not docs:
        raise RuntimeError("Kunde inte hitta SFS 1987:905 hos Riksdagen.")

    doc = next(iter(docs))
    return {
        "dok_id": doc.get("dok_id", ""),
        "datum": doc.get("datum", ""),
        "systemdatum": doc.get("systemdatum", ""),
        "undertitel": doc.get("undertitel", "")
    }

def main():
    today = datetime.date.today().isoformat()
    latest = check_riksdagen_sfs()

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

        status_note = f"# UPPDATERAD: {today} (SFS 1987:905, senast ändrad: {latest.get('undertitel', 'okänt')})"
        if re.search(r"^# UPPDATERAD:.*$", content, flags=re.MULTILINE):
            content = re.sub(r"^# UPPDATERAD:.*$", status_note, content, flags=re.MULTILINE)
        else:
            content = status_note + "\n" + content

        with open(TABLE_FILE, "w", encoding="utf-8") as f:
            f.write(content)

    if law_changed:
        print(f"OBS! Jaktförordningen (1987:905) har uppdaterats hos Riksdagen: {latest}")
    else:
        print(f"Ingen lagändring i SFS 1987:905 per {today}.")

if __name__ == "__main__":
    main()
