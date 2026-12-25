"""scripts/fetch_sp500_list.py: today's S&P 500 members and the date each joined, from Wikipedia. No key.

    python scripts/fetch_sp500_list.py            # -> data/sp500_members.csv  (ticker,added)

Source: https://en.wikipedia.org/wiki/List_of_S%26P_500_companies (the page's wiki source, first table only).
CAVEAT, survivorship: this is TODAY's list. Companies that left the index (and most delisted names, which the
DB does not have either) are missing, so history is seen through survivors. The 'added' date lets the sweep
admit a stock only after it joined, which removes part of that hindsight, not all of it.
Tickers keep Wikipedia's dot for share classes (BRK.B), like the DB.
"""
import argparse, csv, re, urllib.request

URL = "https://en.wikipedia.org/w/index.php?title=List_of_S%26P_500_companies&action=raw"
SYM = re.compile(r"\{\{[A-Za-z]+Symbol\|([A-Z0-9.\-]+)\}\}")
DATE = re.compile(r"^\|\|\s*(\d{4}-\d{2}-\d{2})\b")


def parse(text):
    """[(ticker, added 'YYYY-MM-DD' or '')] from the first wikitable of the page source."""
    body = text.split("{|", 1)[1].split("|}", 1)[0]
    out = []
    for row in body.split("\n|-"):
        m = SYM.search(row)
        if not m:
            continue
        dates = [d.group(1) for d in map(DATE.match, row.splitlines()) if d]
        out.append((m.group(1), dates[0] if dates else ""))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/sp500_members.csv")
    a = ap.parse_args()
    req = urllib.request.Request(URL, headers={"User-Agent": "desk-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = parse(r.read().decode("utf-8"))
    if len(rows) < 450:
        raise SystemExit(f"only {len(rows)} members parsed: page format changed?")
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "added"])
        w.writerows(rows)
    print(f"{len(rows)} members -> {a.out} ({sum(1 for _, d in rows if not d)} without an added date)")


if __name__ == "__main__":
    main()
