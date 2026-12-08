"""Bağlam penceresi yönetimi (Issue #9, FR-13).

Sohbet uzadıkça modele gönderilen içerik modelin bağlam penceresini aşabilir.
`trim_history` en eski mesajları modele gönderilen listeden çıkarır; sistem
promptunu ve son mesajı korur. Yalnızca gönderilen liste kısalır, kayıtlı sohbet
geçmişi (ekran ve veritabanı) olduğu gibi kalır.

Bu modül Streamlit ve Ollama'ya bağımlı değildir, bu yüzden Ollama çalışmadan
test edilebilir.
"""

from src.config import CONTEXT_TOKENS, REPLY_RESERVE_TOKENS

# Token sayısı Ollama'dan alınamadan önce tahmin edilir. Türkçe ekler nedeniyle
# kelimeler çok parçaya bölünür; tek token yaklaşık 3 karakterdir. İngilizce için
# bu oran ~4'tür, yani tahmin güvenli tarafta (biraz fazla) kalır.
CHARS_PER_TOKEN = 3

# Her mesajın rol ve biçim bilgisi için eklenen sabit token payı.
MESSAGE_OVERHEAD_TOKENS = 4

# Bağlam penceresi ve cevaba ayrılan pay src/config.py'dedir.
DEFAULT_CONTEXT_TOKENS = CONTEXT_TOKENS
DEFAULT_REPLY_RESERVE_TOKENS = REPLY_RESERVE_TOKENS

# Kırpma yapıldığında kullanıcıya gösterilecek bilgi notu (KK-13.3).
TRIM_NOTICE = "Sohbet uzun olduğu için en eski mesajlar modele gönderilmedi."


def estimate_tokens(text: str) -> int:
    """Bir metnin token sayısını karakter sayısına bakarak tahmin eder."""
    if not text:
        return 0
    return -(-len(text) // CHARS_PER_TOKEN)  # yukarı yuvarla


def estimate_message_tokens(message: dict) -> int:
    """Tek bir mesajın (rol payı dahil) token sayısını tahmin eder."""
    return estimate_tokens(message.get("content", "")) + MESSAGE_OVERHEAD_TOKENS


def trim_history(
    messages: list[dict],
    system_prompt: str = "",
    max_tokens: int = DEFAULT_CONTEXT_TOKENS,
    reply_reserve: int = DEFAULT_REPLY_RESERVE_TOKENS,
    extra_tokens: int = 0,
) -> tuple[list[dict], bool]:
    """Mesaj geçmişini bağlam penceresine sığacak şekilde kırpar.

    Args:
        messages: Sıralı sohbet mesajları (en eski ilk). Son eleman yeni kullanıcı mesajıdır.
        system_prompt: Her istekte gönderilen sistem promptu; bütçeden düşülür, kırpılmaz.
        max_tokens: Modelin bağlam penceresi (num_ctx).
        reply_reserve: Modelin cevabı için ayrılan token payı.
        extra_tokens: Mesajlara ek olarak gönderilecek içerik (ör. RAG parçaları).

    Returns:
        (modele gönderilecek mesajlar, kırpma yapıldı mı)

    Kurallar:
        - Son mesaj her zaman gönderilir; tek başına bütçeyi aşsa bile (KK-13.2).
        - Önce en eski mesajlar çıkarılır, sıra korunur.
        - Kırpma sonrası listenin başında yetim kalan asistan cevabı da çıkarılır;
          sohbet bir kullanıcı mesajıyla başlamalıdır.
        - Giriş listesi değiştirilmez.
    """
    if not messages:
        return [], False

    budget = max_tokens - reply_reserve - estimate_tokens(system_prompt) - extra_tokens
    budget = max(budget, 0)

    kept: list[dict] = []
    used = 0
    for message in reversed(messages):
        cost = estimate_message_tokens(message)
        if kept and used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()

    while len(kept) > 1 and kept[0].get("role") == "assistant":
        kept.pop(0)

    return kept, len(kept) < len(messages)
