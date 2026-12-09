import datetime
import json
import os
import re
import urllib.request

RIKSDAGEN_ENDPOINTS = [
    "https://riksdagen.se",
    "https://riksdagen.se"
]
STATE_FILE = "sfs_state.json"
TABLE_FILE = "jakttider.txt"


def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "curl/8.5.0",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        status_code = resp.getcode()
        raw = resp.read().decode("utf-8-sig", errors="replace").strip()
        if not raw:
            raise ValueError(f"Tomt svar fran {url} (HTTP {status_code})")
        if raw.startswith("<"):
            raise ValueError(f"Fick HTML istallet for JSON fran {url} (HTTP {status_code})")
        return json.loads(raw)


def check_riksdagen_sfs():
    last_err = None
    for url in RIKSDAGEN_ENDPOINTS:
        try:
            data = fetch_json(url)
            # 1. Direktdokument: {"dokumentstatus": {"dokument": {...}}}
            if "dokumentstatus" in data:
                doc = data["dokumentstatus"].get("dokument", {})
                return {
                    "dok_id": doc.get("dok_id", "sfs-1987-905"),
                    "datum": doc.get("datum", ""),
                    "systemdatum": doc.get("systemdatum", ""),
                    "undertitel": doc.get("undertitel", "SFS 1987:905")
                }
            # 2. Dokumentlista: {"dokumentlista": {"dokument": [...]}}
            if "dokumentlista" in data:
                docs = data["dokumentlista"].get("dokument", [])
                if isinstance(docs, dict):
                    docs = [docs]
                if docs:
                    doc = next(iter(docs))
                    return {
                        "dok_id": doc.get("dok_id", "sfs-1987-905"),
                        "datum": doc.get("datum", ""),
                        "systemdatum": doc.get("systemdatum", ""),
                        "undertitel": doc.get("undertitel", "SFS 1987:905")
                    }
        except Exception as e:
            last_err = e

    raise RuntimeError(f"Alla Riksdagen-endpoints misslyckades. Senaste fel: {last_err}")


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
