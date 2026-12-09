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
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Jaktkalender/1.0",
            "Accept": "application/json, text/plain, */*"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        status_code = resp.getcode()
        raw = resp.read().decode("utf-8-sig", errors="replace").strip()
        if not raw:
            raise ValueError(f"Tomt svar fran Riksdagen (HTTP {status_code})")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            preview = raw[:120].replace("\n", " ")
            raise ValueError(f"Ogiltigt JSON (HTTP {status_code}): {e} | Svar: {preview}")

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
    api_ok = False

    try:
        latest = check_riksdagen_sfs()
        api_ok = True
    except Exception as e:
        print(f"::warning::Varning vid API-anrop mot Riksdagen: {e}")
        latest = {"systemdatum": "api-offline", "undertitel": "SFS 1987:905"}

    prev = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            prev = json.load(f)

    law_changed = api_ok and (prev.get("systemdatum") != latest.get("systemdatum"))

    if api_ok:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(latest, f, ensure_ascii=False, indent=2)

    if os.path.exists(TABLE_FILE):
        with open(TABLE_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        sfs_label = latest.get("undertitel") or "SFS 1987:905"
        status_note = f"# UPPDATERAD: {today} ({sfs_label})"

        if re.search(r"^# UPPDATERAD:.*$", content, flags=re.MULTILINE):
            content = re.sub(r"^# UPPDATERAD:.*$", status_note, content, flags=re.MULTILINE)
        else:
            content = status_note + "\n" + content

        with open(TABLE_FILE, "w", encoding="utf-8") as f:
            f.write(content)

    if law_changed:
        print(f"::warning::Jaktförordningen (SFS 1987:905) har uppdaterats hos Riksdagen! Kontrollera jakttider.txt (inkl. älg, klövvilt och småvilt). Nytt systemdatum: {latest.get('systemdatum')}")
        print(f"Detaljer: {json.dumps(latest, ensure_ascii=False)}")
    else:
        print(f"Ingen ny lagändring i SFS 1987:905 per {today}.")


if __name__ == "__main__":
    main()
