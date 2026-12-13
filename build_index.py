#!/usr/bin/env python3
"""Build SQLite FTS5 (trigram) index + per-chat Markdown from messages.jsonl."""
import argparse, json, os, re, sqlite3
from collections import defaultdict

def safe(name):
    return re.sub(r'[\\/:*?"<>|]', "_", name)[:80]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jsonl", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--md", default="markdown")
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(a.jsonl, encoding="utf-8")]
    rows.sort(key=lambda r: (r["chat"], r["ts"]))

    if os.path.exists(a.db):
        os.remove(a.db)
    con = sqlite3.connect(a.db)
    con.execute("CREATE TABLE msgs(id INTEGER PRIMARY KEY, chat TEXT, side TEXT, sender TEXT, ts TEXT, type TEXT, text TEXT)")
    con.execute("CREATE VIRTUAL TABLE fts USING fts5(chat, sender, text, content='msgs', content_rowid='id', tokenize='trigram')")
    con.executemany("INSERT INTO msgs(chat,side,sender,ts,type,text) VALUES(?,?,?,?,?,?)",
                    [(r["chat"], r["side"], r["sender"], r["ts"], r["type"], r["text"]) for r in rows])
    con.execute("INSERT INTO fts(rowid,chat,sender,text) SELECT id,chat,sender,text FROM msgs")
    con.commit()
    print("rows:", con.execute("select count(*) from msgs").fetchone()[0])

    os.makedirs(a.md, exist_ok=True)
    byc = defaultdict(list)
    for r in rows: byc[r["chat"]].append(r)
    for chat, ms in byc.items():
        ms.sort(key=lambda x: x["ts"])
        lines = ["# " + chat, "", "- messages: " + str(len(ms)), "- range: " + ms[0]["ts"] + " -> " + ms[-1]["ts"], ""]
        cur = None
        for m in ms:
            d = m["ts"][:10]
            if d != cur:
                lines += ["", "## " + d, ""]; cur = d
            who = "me" if m["side"] == "right" else (m["sender"] or "?")
            lines.append("- " + m["ts"][11:16] + " " + who + ": " + (m["text"] or "[" + m["type"] + "]"))
        open(os.path.join(a.md, safe(chat) + ".md"), "w", encoding="utf-8").write("\n".join(lines))
    print("markdown:", len(byc))

if __name__ == "__main__":
    main()
