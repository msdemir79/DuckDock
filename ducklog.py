"""DuckDock günlük kaydı: dönen dosya, global hata yakalayıcılar ve son satırlar.

Yalnızca standart kütüphane kullanılır (PySide6 yok). Modül içe aktarıldığında
günlük kurulmaz; ana uygulama başlarken ``install()`` çağırır.
"""
import logging
import os
import re
import sys
import tempfile
import threading
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

__all__ = ["setup", "get_logger", "excepthook", "install", "log_exc",
           "tail", "log_path", "last_error"]

APP_DIR = "DuckDock"
LOG_NAME = "duckdock"
LOG_FILE = "duckdock.log"
DEFAULT_MAX_BYTES = 512 * 1024
DEFAULT_BACKUPS = 2
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_BACKUP_RE = re.compile(r"^duckdock\.log\.(\d+)$")

_lock = threading.RLock()   # setup/install eşzamanlı çağrılırsa sıraya sokar
_handler = None             # bu modülün taktığı RotatingFileHandler
_log_file = None            # setup'ın seçtiği etkin dosya (Path)
_last_error = ""            # son setup hatası (tanılama için)


def _candidates():
    """Günlük yolu adayları: önce LOCALAPPDATA, sonra APPDATA, en son temp."""
    paths = []
    for env in ("LOCALAPPDATA", "APPDATA"):
        base = (os.environ.get(env) or "").strip()
        if base:
            paths.append(Path(base) / APP_DIR / "logs" / LOG_FILE)
    paths.append(Path(tempfile.gettempdir()) / APP_DIR / "logs" / LOG_FILE)
    # Aynı yol iki kez denenmesin (iki değişken aynı klasörü gösteriyorsa).
    unique, seen = [], set()
    for path in paths:
        key = str(path).lower() if os.name == "nt" else str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _backup_files(path):
    """Rotasyon yedeklerini eskiden yeniye döndürür (duckdock.log.1, .2, ...)."""
    try:
        found = []
        for item in path.parent.iterdir():
            match = _BACKUP_RE.match(item.name)
            if match and item.is_file():
                found.append((int(match.group(1)), item))
        found.sort(key=lambda pair: pair[0])
        return [item for _, item in found]
    except OSError:
        return []


def _current_file():
    """Etkin günlük dosyası: setup seçtiyse o, değilse ilk aday (LOCALAPPDATA)."""
    if _log_file is not None:
        return _log_file
    return _candidates()[0]


def log_path():
    """Günlük dosyasının tam yolunu döndürür."""
    try:
        return str(_current_file())
    except Exception:
        return ""


def get_logger(name=LOG_NAME):
    """Adı verilen günlükçüyü döndürür; varsayılan kaynak adı 'duckdock'tır."""
    return logging.getLogger(name)


def _drop_handlers(root):
    """Bu modülün önceki handler'ını kapatıp kök günlükçüden çıkarır."""
    global _handler
    for old in list(root.handlers):
        if getattr(old, "_ducklog", False):
            try:
                root.removeHandler(old)
            except Exception:
                pass
            try:
                old.close()
            except Exception:
                pass
    if _handler is not None:
        try:
            _handler.close()
        except Exception:
            pass
    _handler = None


def setup(max_bytes=DEFAULT_MAX_BYTES, backups=DEFAULT_BACKUPS):
    """Dönen dosya günlüğünü kurar; başarılıysa True, aksi halde False döndürür.

    Günlük yolu: %LOCALAPPDATA%\\DuckDock\\logs\\duckdock.log; bu konum
    kullanılamazsa %APPDATA%, en son geçici klasör denenir. Hiçbir hata
    çağırana yayılmaz; son hata ``last_error()`` ile okunabilir.
    """
    global _handler, _log_file, _last_error
    try:
        max_bytes = int(max_bytes)
        if max_bytes < 1:
            max_bytes = DEFAULT_MAX_BYTES
    except (TypeError, ValueError):
        max_bytes = DEFAULT_MAX_BYTES
    try:
        backups = max(0, int(backups))
    except (TypeError, ValueError):
        backups = DEFAULT_BACKUPS

    try:
        with _lock:
            root = logging.getLogger()
            _drop_handlers(root)
            _log_file = None
            _last_error = ""
            for path in _candidates():
                handler = None
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    handler = RotatingFileHandler(
                        str(path), maxBytes=max_bytes, backupCount=backups,
                        encoding="utf-8", errors="replace",
                    )
                    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
                    handler._ducklog = True
                    root.addHandler(handler)
                    root.setLevel(logging.INFO)
                    _handler = handler
                    _log_file = path
                    try:
                        logging.getLogger(LOG_NAME).info("Günlük başlatıldı: %s", path)
                    except Exception:
                        pass
                    _last_error = ""
                    return True
                except Exception as err:
                    _last_error = f"{type(err).__name__}: {err}"
                    if handler is not None:
                        try:
                            root.removeHandler(handler)
                        except Exception:
                            pass
                        try:
                            handler.close()
                        except Exception:
                            pass
                    if _handler is handler:
                        _handler = None
                    _log_file = None
                    continue
            return False
    except BaseException as err:      # güvenlik ağı: setup asla uygulamayı çökertmez
        _last_error = f"{type(err).__name__}: {err}"
        try:
            _drop_handlers(logging.getLogger())
        except Exception:
            pass
        _log_file = None
        return False


def last_error():
    """Son setup hatasının kısa metni; hata yoksa "" döndürür."""
    return _last_error


def log_exc(where="", exc=None):
    """Etkin istisnayı (veya ``exc`` verildiyse onu) traceback ile günlüğe yazar.

    ``where`` hatanın oluştuğu bağlamı anlatır. Etkin istisna yoksa uyarı
    yazılır. İstisna kaydedildiyse True, aksi halde False döndürür.
    """
    try:
        info = None
        if exc is None:
            info = sys.exc_info()
        elif isinstance(exc, tuple) and len(exc) == 3:
            info = exc
        elif isinstance(exc, BaseException):
            info = (type(exc), exc, exc.__traceback__)
        if info is None:
            get_logger().error("%s: %s", where or "log_exc", exc)
            return False
        exc_type, exc_value, exc_tb = info
        if exc_type is None:
            context = f" ({where})" if where else ""
            get_logger().warning("log_exc: etkin istisna yok%s", context)
            return False
        try:
            text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb)).rstrip()
        except Exception:
            text = f"{exc_type!r}: {exc_value!r}"
        prefix = f"{where}: " if where else ""
        get_logger().error("%s%s", prefix, text)
        return True
    except BaseException:
        return False


def excepthook(exc_type, exc_value=None, exc_tb=None):
    """Yakalanmamış hatayı tam traceback ile günlüğe yazar; asla istisna fırlatmaz.

    ``sys.excepthook`` için (exc_type, exc_value, exc_tb) alır. ``threading``
    tarafından tek argümanla (ExceptHookArgs) çağrıldığında bunu çözümler ve
    iş parçacığı adını da bağlama ekler; iki kancaya da doğrudan bağlanabilir.
    """
    try:
        thread_name = ""
        if exc_value is None and exc_tb is None:
            if isinstance(exc_type, threading.ExceptHookArgs):
                args = exc_type
                exc_type, exc_value, exc_tb = (args.exc_type, args.exc_value,
                                               args.exc_traceback)
                thread = getattr(args, "thread", None)
                thread_name = getattr(thread, "name", "") or ""
            elif isinstance(exc_type, tuple) and len(exc_type) == 3:
                exc_type, exc_value, exc_tb = exc_type
        if exc_type is None:
            return
        if not thread_name:
            try:
                thread_name = threading.current_thread().name
            except Exception:
                thread_name = ""
        where = f"iş parçacığı: {thread_name}" if thread_name else "bilinmeyen iş parçacığı"
        try:
            text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb)).rstrip()
        except Exception:
            text = f"{exc_type!r}: {exc_value!r}"
        get_logger().error("Yakalanmamış istisna (%s):\n%s", where, text)
    except BaseException:
        pass


def install():
    """Günlüğü kurar ve sys/threading excepthook'larını bağlar; tekrar çağrılabilir.

    Ayarlar > Tanılama sayfası yalnızca ``tail()`` kullanır; ayrıca dışa
    aktarma gerekmez. Dönüş: setup başarısı (True/False).
    """
    ok = setup()
    try:
        sys.excepthook = excepthook
        threading.excepthook = excepthook
    except Exception:
        return False
    return ok


def tail(lines=60):
    """Günlük dosyasının son ``lines`` satırını döndürür; dosya yoksa "".

    Satırlar eskiden yeniye sıralanır; gerektiğinde dönüşüm yedekleri
    (duckdock.log.1, .2, ...) da okunur. Hiçbir hata çağırana yayılmaz.
    """
    try:
        count = int(lines)
    except (TypeError, ValueError):
        count = 60
    if count <= 0:
        return ""
    try:
        path = _current_file()
        if not path.is_file():            # asıl günlük yoksa yedeklere bakmadan "" dön
            return ""
        picked = []
        for item in [path] + _backup_files(path):
            try:
                text = item.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if not text:
                continue
            part = text.splitlines()
            if not part:
                continue
            picked[0:0] = part[-count:]
            if len(picked) >= count:
                break
        return "\n".join(picked[-count:])
    except Exception:
        return ""


if __name__ == "__main__":
    # Yönlendirilen çıktıda Türkçe karakterler bozulmasın (konsolda kod sayfası korunur).
    try:
        if sys.stdout is not None:
            if sys.stdout.isatty():
                sys.stdout.reconfigure(errors="replace")
            else:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ok = setup()
    print("DuckDock günlük self-testi")
    print("setup():", ok)
    print("log_path():", log_path())
    log = get_logger()
    log.info("Self-test başladı")
    try:
        raise RuntimeError("self-test: bilinçli hata")
    except RuntimeError:
        log_exc("self-test / log_exc")
    print("--- tail(5) ---")
    print(tail(5))
