import datetime
import json
import os
import re
import urllib.request

HOST_RD = "data." + "riksdagen.se"
HOST_RK = "rkrattsbaser." + "gov.se"

ENDPOINTS = [
    f"https://{HOST_RD}/dokument/sfs-1987-905.json",
    f"https://{HOST_RD}/dokumentlista/?avd=dokument&doktyp=sfs&sok=1987%3A905&utformat=json"
]
STATE_FILE = "sfs_state.json"
TABLE_FILE = "jakttider.txt"


def fetch_text(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "curl/8.5.0",
            "Accept": "application/json, text/html;q=0.9"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.getcode(), resp.read().decode("utf-8-sig", errors="replace").strip()


def check_riksdagen_sfs():
    errors = []

    for url in ENDPOINTS:
        try:
            code, raw = fetch_text(url)
            if not raw or raw.startswith("<"):
                errors.append(f"{url} gav HTML/tomt (HTTP {code})")
                continue

            data = json.loads(raw)
            if "dokumentstatus" in data:
                doc = data["dokumentstatus"].get("dokument", {})
                return {
                    "dok_id": doc.get("dok_id", "sfs-1987-905"),
                    "datum": doc.get("datum", ""),
                    "systemdatum": doc.get("systemdatum", ""),
                    "undertitel": doc.get("undertitel", "SFS 1987:905")
                }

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
            errors.append(f"{url}: {e}")

    # Reserv: Kontrollera Regeringskansliets rättsdatabas (SFSR) for SFS 1987:905
    try:
        rk_url = f"https://{HOST_RK}/sfsr?bet=1987:905"
        code, html = fetch_text(rk_url)
        m = re.search(r"Ändrad t\.o\.m\.\s*(SFS\s*\d{4}:\d+)", html)
        if m:
            latest_sfs = m.group(1)
            return {
                "dok_id": "sfs-1987-905",
                "datum": "",
                "systemdatum": latest_sfs,
                "undertitel": f"SFS 1987:905 ({latest_sfs})"
            }
        errors.append(f"{rk_url} hittade ej 'Ändrad t.o.m.' (HTTP {code})")
    except Exception as e:
        errors.append(f"RK-reserv: {e}")

    raise RuntimeError(" | ".join(errors))


def main():
    today = datetime.date.today().isoformat()
    api_ok = False

    try:
        latest = check_riksdagen_sfs()
        api_ok = True
    except Exception as e:
        print(f"::warning::Varning vid API-anrop: {e}")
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

    if api_ok:
        print(f"Kontroll OK! Aktuell status: {json.dumps(latest, ensure_ascii=False)}")

    if law_changed:
        print(f"::warning::Jaktförordningen (SFS 1987:905) har uppdaterats! Kontrollera jakttider.txt (inkl. älg, klövvilt och småvilt). Ny status: {latest.get('systemdatum')}")
    elif api_ok:
        print(f"Ingen ny lagändring i SFS 1987:905 per {today}.")


if __name__ == "__main__":
    main()
