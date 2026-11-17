# Exporte les échanges (utilisateur / assistant, sans les appels d'outils) d'un journal de session Claude Code en Markdown.
# Usage : python -I scripts/export-echanges.py <session.jsonl> <sortie.md>
import json, re, sys
src, out = sys.argv[1], sys.argv[2]
msgs = []
for line in open(src, encoding="utf-8"):
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("type") not in ("user", "assistant") or o.get("isSidechain"):
        continue
    m = o.get("message") or {}
    role = m.get("role")
    c = m.get("content")
    parts = []
    if isinstance(c, str):
        parts.append(c)
    elif isinstance(c, list):
        for b in c:
            if isinstance(b, dict) and b.get("type") == "text":
                parts.append(b.get("text", ""))
    text = "\n\n".join(p for p in parts if p and p.strip())
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    text = re.sub(r"</?pasted_content[^>]*>", "", text).strip()
    if not text:
        continue
    if role == "user" and (text.startswith("[Request interrupted") or text.startswith("This session is being continued")):
        continue
    msgs.append((o.get("timestamp", ""), role, text))

merged = []
for ts, role, text in msgs:
    if merged and merged[-1][1] == role:
        merged[-1] = (merged[-1][0], role, merged[-1][2] + "\n\n" + text)
    else:
        merged.append((ts, role, text))

sid = src.replace("\\", "/").split("/")[-1].split(".")[0]
nu = sum(1 for m in merged if m[1] == "user")
na = sum(1 for m in merged if m[1] == "assistant")
with open(out, "w", encoding="utf-8") as f:
    f.write("# ZakatBot — échanges de la session\n\n")
    f.write(f"Session `{sid}`, du {merged[0][0][:10]} au {merged[-1][0][:10]}. "
            f"{nu} messages utilisateur, {na} réponses. Appels d'outils et résultats omis.\n\n---\n\n")
    for ts, role, text in merged:
        t = ts.replace("T", " ")[:16]
        who = "👤 Utilisateur" if role == "user" else "🤖 Claude"
        f.write(f"## {who} · {t}\n\n{text}\n\n---\n\n")
print(len(merged), "messages")
