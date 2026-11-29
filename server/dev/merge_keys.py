"""Copy API keys (OpenAlex, Semantic Scholar, DeepL) and the translation language from an old data folder's
config.json into the desktop app's, filling only settings that are empty there. Never prints a key.
    python server/dev/merge_keys.py OLD_DATA_DIR NEW_DATA_DIR"""
import json
import sys
from pathlib import Path

old, new = Path(sys.argv[1]) / "config.json", Path(sys.argv[2]) / "config.json"
a = json.loads(old.read_text(encoding="utf-8-sig"))
b = json.loads(new.read_text(encoding="utf-8-sig"))
copied = []
for k in ("openalex_api_key", "s2_api_key", "deepl_api_key", "translate_lang"):
    if (a.get(k) or "").strip() and not (b.get(k) or "").strip():
        b[k] = a[k]
        copied.append(k)
if copied:
    tmp = new.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(new)
print("copied:", copied or "nothing (already set or not present)")
print("now set in new config:", [k for k in ("openalex_api_key", "s2_api_key", "deepl_api_key") if (b.get(k) or "").strip()])
