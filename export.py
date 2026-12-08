"""Mevcut oturumdaki sohbetin dışa aktarılması (Issue #11)."""

import json
from datetime import datetime

ROLE_LABELS = {"user": "Kullanıcı", "assistant": "Asistan"}

# Dosya biçimi -> MIME türü
EXPORT_FORMATS = {"md": "text/markdown", "txt": "text/plain", "json": "application/json"}


def format_response_info(msg: dict) -> str:
    """Asistan cevabının model ve süre bilgisini tek satırda döndürür."""
    info = f"Model: {msg['model']}"
    # Süre eksik olabilir (ör. eski kayıtlar); bu durumda yalnızca model gösterilir
    if msg.get("duration") is not None:
        info += f" · Yanıt süresi: {msg['duration']:.1f} sn"
    return info


def export_json(messages: list[dict]) -> str:
    """Mesajları dışa aktarma tarihi, model adı ve yanıt süreleriyle JSON'a çevirir."""
    models = [m["model"] for m in messages if "model" in m]
    items = []
    for msg in messages:
        item = {"role": msg["role"], "content": msg["content"]}
        if "model" in msg:
            item["model"] = msg["model"]
            if msg.get("duration") is not None:
                item["duration_seconds"] = round(msg["duration"], 3)
        items.append(item)
    data = {
        "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "model": models[-1] if models else None,
        "messages": items,
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def export_chat(messages: list[dict], fmt: str) -> str:
    """Mesajları sırayla, rol ve yanıt bilgileriyle .md, .txt veya .json metnine çevirir."""
    if fmt == "json":
        return export_json(messages)
    markdown = fmt == "md"
    blocks = ["# Sohbet dökümü" if markdown else "SOHBET DÖKÜMÜ"]
    for msg in messages:
        role = ROLE_LABELS.get(msg["role"], msg["role"])
        heading = f"## {role}" if markdown else f"[{role}]"
        block = f"{heading}\n\n{msg['content']}"
        if "model" in msg:
            info = format_response_info(msg)
            block += f"\n\n_{info}_" if markdown else f"\n\n({info})"
        blocks.append(block)
    return "\n\n".join(blocks) + "\n"
