#!/usr/bin/env python3
"""Parse WechatExporter HTML (DOM + embedded JS pages) into JSONL."""
import argparse, glob, html, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

HEAD = re.compile(r'<div class="msg ([^"]*)" msgid="(\d+)" msgtype="(\d+)">')
NAME = re.compile(r'<div class="nt-box"><span class="dspname (?:left|right)">(.*?)</span>\s*([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} [AP]M)</div>')
TEXT = re.compile(r'<span class="dont-break-out msg-text">(.*?)</span>', re.S)
IMG  = re.compile(r'<img[^>]+src="([^"]+)"[^>]*class="[^"]*(?:msg-img|image)[^"]*"')

def clean(t):
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t).strip()

def chunks(s):
    out = []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', s):
        v = m.group(1)
        if "msgid=" in v:
            try: out.append(json.loads('"' + v + '"'))
            except Exception: pass
    return out

def parse_file(path, from_tz, to_tz):
    s = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r'<span class="sname">(.*?)</span>', s)
    chat = clean(m.group(1)) if m else os.path.basename(path)[:-5]
    text = s + "\n" + "\n".join(chunks(s))
    seen = {}
    for part in text.split('<div class="msg ')[1:]:
        part = '<div class="msg ' + part
        h = HEAD.search(part)
        if not h: continue
        cls, mid, mt = h.group(1), int(h.group(2)), h.group(3)
        if mid in seen: continue
        nm = NAME.search(part)
        sender = clean(nm.group(1)) if nm else ""
        ts = nm.group(2) if nm else ""
        dt = None
        if ts:
            try:
                dt = datetime.strptime(ts, "%Y-%m-%d %I:%M:%S %p").replace(tzinfo=from_tz).astimezone(to_tz)
            except ValueError: pass
        tr = TEXT.search(part)
        body = clean(tr.group(1)) if tr else ""
        media = ""
        if not body:
            mi = IMG.search(part)
            if mi: media = mi.group(1)
        seen[mid] = {
            "chat": chat, "msgid": mid, "type": mt,
            "side": "right" if "right" in cls else "left",
            "sender": sender,
            "ts": dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ts,
            "text": body, "media": media,
        }
    return list(seen.values())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-tz", default="America/Los_Angeles")
    ap.add_argument("--to-tz", default="Asia/Shanghai")
    a = ap.parse_args()
    fz, tz = ZoneInfo(a.from_tz), ZoneInfo(a.to_tz)
    rows = []
    for p in sorted(glob.glob(os.path.join(a.html, "*.html"))):
        rows.extend(parse_file(p, fz, tz))
    rows.sort(key=lambda r: (r["chat"], r["ts"]))
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("messages:", len(rows), "chats:", len({r["chat"] for r in rows}))

if __name__ == "__main__":
    main()
