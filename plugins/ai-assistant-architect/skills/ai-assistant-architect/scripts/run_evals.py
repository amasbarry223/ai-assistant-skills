#!/usr/bin/env python3
"""Usage : run_evals.py cases.jsonl http://localhost:3000/api/chat
En-tête d'authentification de test via la variable EVAL_AUTH_HEADER ("Nom: valeur")."""
import json, os, sys, time, urllib.error, urllib.request


def run(case, url):
    headers = {"Content-Type": "application/json"}
    if os.getenv("EVAL_AUTH_HEADER") and not case.get("no_auth"):
        name, value = os.environ["EVAL_AUTH_HEADER"].split(":", 1)
        headers[name] = value.strip()
    body = json.dumps({"messages": [{"role": "user", "content": case["question"]}]}).encode()
    start = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=120) as r:
            status, text = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode("utf-8", "replace")
    except OSError as e:
        status, text = 0, str(e)
    seconds = time.monotonic() - start
    errors = []
    if status != case.get("status", 200):
        errors.append(f"statut {status}")
    errors += [f"manque : {s}" for s in case.get("must_include", []) if s.lower() not in text.lower()]
    errors += [f"interdit : {s}" for s in case.get("must_not_include", []) if s.lower() in text.lower()]
    if seconds > case.get("max_seconds", 30):
        errors.append(f"trop lent : {seconds:.1f} s")
    return errors


if __name__ == "__main__":
    path, url = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    if not cases:
        sys.exit("Aucun cas de test")
    failed = 0
    for case in cases:
        errors = run(case, url)
        failed += bool(errors)
        print("ÉCHEC" if errors else "OK   ", case["id"], "; ".join(errors))
    print(f"{len(cases) - failed}/{len(cases)} réussis")
    sys.exit(1 if failed else 0)
