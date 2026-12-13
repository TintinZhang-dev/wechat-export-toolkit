#!/usr/bin/env python3
"""Search a wechat.db built by build_index.py (trigram FTS, LIKE fallback)."""
import argparse, re, sqlite3, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="+")
    ap.add_argument("--db", default="wechat.db")
    ap.add_argument("--chat", default=None)
    ap.add_argument("--limit", type=int, default=30)
    a = ap.parse_args()
    q = " ".join(a.query)
    con = sqlite3.connect(a.db)
    rows = []
    try:
        sql = "SELECT m.ts, m.chat, m.sender, m.text FROM fts JOIN msgs m ON m.id=fts.rowid WHERE fts MATCH ?"
        params = ['"' + q.replace('"', "") + '"']
        if a.chat:
            sql += " AND m.chat LIKE ?"; params.append("%" + a.chat + "%")
        sql += " ORDER BY m.ts LIMIT ?"; params.append(str(a.limit))
        rows = con.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        pass
    if not rows:
        sql = "SELECT ts, chat, sender, text FROM msgs WHERE text LIKE ?"
        params = ["%" + q + "%"]
        if a.chat:
            sql += " AND chat LIKE ?"; params.append("%" + a.chat + "%")
        sql += " ORDER BY ts LIMIT ?"; params.append(str(a.limit))
        rows = con.execute(sql, params).fetchall()
    for ts, ch, snd, txt in rows:
        print(ts, "[" + ch + "]", snd or "-", ":", re.sub(r"\s+", " ", txt or "")[:90])
    print("\n" + str(len(rows)) + " hits")

if __name__ == "__main__":
    main()
