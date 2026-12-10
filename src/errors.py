"""Ollama hatalarını kullanıcıya anlaşılır Türkçe mesajlara çevirir (Issue #9, FR-14, FR-15, FR-17).

Kullanıcıya traceback yerine sorunun nedenini ve çözüm adımını gösteririz.
Hata türleri sınıf adına ve mesaja bakılarak tanınır; böylece bu modül `ollama`
ve `httpx` kütüphanelerini içe aktarmadan, Ollama çalışmadan test edilebilir.
"""

MAX_DETAIL_CHARS = 200

OLLAMA_DOWN = (
    "Ollama'ya bağlanılamadı. Ollama uygulamasını başlatın veya terminalde "
    "`ollama serve` komutunu çalıştırın, sonra tekrar deneyin."
)


def _class_names(exc: BaseException) -> set[str]:
    """Hatanın ve üst sınıflarının adları (ör. httpx.ConnectError -> {"ConnectError", ...})."""
    return {cls.__name__ for cls in type(exc).__mro__}


def _is_connection_error(exc: BaseException) -> bool:
    if isinstance(exc, ConnectionError):
        return True
    names = _class_names(exc)
    # Cevap sırasında Ollama kapanırsa httpx bağlantının yarıda kesildiğini bildirir.
    if names & {"ConnectError", "ConnectTimeout", "ConnectionRefusedError", "RemoteProtocolError"}:
        return True
    text = str(exc).lower()
    return any(
        marker in text
        for marker in ("failed to connect", "peer closed connection", "incomplete chunked read")
    )


def _is_timeout(exc: BaseException) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    return bool(_class_names(exc) & {"TimeoutException", "ReadTimeout", "WriteTimeout", "PoolTimeout"})


def user_message(exc: BaseException, model: str | None = None) -> str:
    """Bir hatayı kullanıcıya gösterilecek, çözüm önerili Türkçe mesaja çevirir.

    Args:
        exc: Yakalanan hata.
        model: Hata sırasında kullanılan model adı (varsa mesaja eklenir).
    """
    text = str(exc)
    lowered = text.lower()
    status = getattr(exc, "status_code", None)
    model_name = f"`{model}`" if model else "Seçilen model"

    # Ollama kapalı veya ulaşılamıyor (FR-14)
    if _is_connection_error(exc):
        return OLLAMA_DOWN

    # Zaman aşımı (FR-17)
    if _is_timeout(exc):
        return (
            "Model zamanında yanıt vermedi. Tekrar deneyin ya da kenar çubuğundan "
            "daha küçük bir model seçin."
        )

    # Model bulunamadı (FR-15)
    if status == 404 or "not found" in lowered:
        pull = f"`ollama pull {model}`" if model else "`ollama pull <model>`"
        return (
            f"{model_name} bulunamadı. Terminalde {pull} komutuyla indirin "
            "ya da kenar çubuğundan başka bir model seçin."
        )

    # Bellek yetersiz (FR-15)
    if "memory" in lowered:
        return (
            f"{model_name} bilgisayarın belleğine sığmadı. Kenar çubuğundan daha küçük "
            "bir model seçin ve diğer uygulamaları kapatmayı deneyin."
        )

    # Beklenmeyen hata: traceback yok, kısa ayrıntı var
    detail = text.strip().replace("\n", " ")
    if len(detail) > MAX_DETAIL_CHARS:
        detail = detail[:MAX_DETAIL_CHARS].rstrip() + "…"
    suffix = f" Ayrıntı: {detail}" if detail else ""
    return f"Beklenmeyen bir hata oluştu. Tekrar deneyin; sorun sürerse sayfayı yenileyin.{suffix}"
