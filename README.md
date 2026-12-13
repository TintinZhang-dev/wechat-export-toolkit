# wechat-export-toolkit

Turn a WechatExporter HTML dump into a searchable local archive (SQLite FTS5 + Markdown).

## Why this exists

WechatExporter writes one HTML file per chat. Two things bite you:

1. **Only the first page is in the DOM.** Later pages live as JSON-escaped strings inside a `<script>` array. A naive parser silently returns half the messages.
2. **Timestamps use the exporting machine's local time** (America/Los_Angeles in our case), with DST. A fixed +16h offset is wrong from March to November.

This toolkit handles both, then builds a trigram FTS5 index so Chinese substring search works.

## Usage

```bash
python3 wechat_parse.py --html ./htmls --out messages.jsonl --from-tz America/Los_Angeles --to-tz Asia/Shanghai
python3 build_index.py --jsonl messages.jsonl --db wechat.db --md ./markdown
python3 wx.py "keyword" --db wechat.db --limit 20
```

## Files

- `wechat_parse.py` — parse DOM + embedded JS pages, dedupe by msgid, convert timezone.
- `build_index.py` — SQLite table + FTS5 (trigram), per-chat Markdown.
- `wx.py` — CLI search over the index.

## Notes

- No chat data is included in this repo; scripts only.
- Filenames from Windows may look mojibake in `ls`; read the HTML `<title>`/`sname` instead of trusting the filename.
- `msgtype` map: 1 text, 3 image, 34 voice, 43 video, 47 sticker, 49 app/link, 10000 system.

---

# 微信导出工具箱

把 WechatExporter 的 HTML 导出变成可检索的本地档案（SQLite FTS5 + Markdown）。

## 两个坑

1. **只有第一页在 DOM 里**，后续分页藏在 `<script>` 的 JSON 字符串数组中；普通解析器会静默丢一半消息。
2. **时间戳是导出机器的本地时间**（我们这里是洛杉矶），还带夏令时；固定 +16 小时在 3–10 月是错的。

## 用法

```bash
python3 wechat_parse.py --html ./htmls --out messages.jsonl --from-tz America/Los_Angeles --to-tz Asia/Shanghai
python3 build_index.py --jsonl messages.jsonl --db wechat.db --md ./markdown
python3 wx.py "关键词" --db wechat.db --limit 20
```

仓库不含任何聊天数据，只有脚本。