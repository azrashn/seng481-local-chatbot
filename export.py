"""Mevcut oturumdaki sohbetin dışa aktarılması (Issue #11)."""

ROLE_LABELS = {"user": "Kullanıcı", "assistant": "Asistan"}

# Dosya biçimi -> MIME türü
EXPORT_FORMATS = {"md": "text/markdown", "txt": "text/plain"}


def format_response_info(msg: dict) -> str:
    """Asistan cevabının model ve süre bilgisini tek satırda döndürür."""
    return f"Model: {msg['model']} · Yanıt süresi: {msg['duration']:.1f} sn"


def export_chat(messages: list[dict], fmt: str) -> str:
    """Mesajları sırayla, rol ve yanıt bilgileriyle .md veya .txt metnine çevirir."""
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
