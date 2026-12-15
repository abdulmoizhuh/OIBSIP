"""Local configuration and non-sensitive diagnostics."""
import os
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')

def env(name, default=''):
    return os.getenv(name, default).strip()

def integer(name, default, low, high):
    try: return min(high, max(low, int(env(name, str(default)))))
    except ValueError: return default

def flag(name, default=False):
    return env(name, str(default)).lower() in ('1','true','yes','on')

def timezone():
    try: return ZoneInfo(env('TIMEZONE','Asia/Karachi'))
    except Exception: return ZoneInfo('UTC')

def read_json(path, default):
    try: return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError): return default

def write_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8'); tmp.replace(path)

def setup_logging(path):
    """Create an assistant-owned logger, not a shared global file handler."""
    log = logging.Logger('nova', getattr(logging, env('LOG_LEVEL', 'INFO').upper(), logging.INFO))
    log.propagate = False
    handler = RotatingFileHandler(path, maxBytes=200000, backupCount=2, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    log.addHandler(handler)
    return log


def close_logging(log):
    """Detach and close file handlers so Windows can release log files."""
    for handler in list(log.handlers):
        log.removeHandler(handler)
        try:
            handler.flush()
        finally:
            handler.close()
    log.addHandler(logging.NullHandler())


AI_KEYS = {'gemini': 'GEMINI_API_KEY', 'openai': 'OPENAI_API_KEY'}

def ai_config_error():
    provider = env('AI_PROVIDER', 'gemini').lower()
    if provider not in AI_KEYS:
        return 'Set AI_PROVIDER to gemini or openai in .env.'
    missing = [k for k in (AI_KEYS[provider], 'AI_MODEL') if not env(k)]
    return 'Set ' + ' and '.join(missing) + ' in .env.' if missing else ''

def vosk_path():
    path = env('VOSK_MODEL')
    return ROOT / path if path else None

def status():
    provider = env('AI_PROVIDER', 'gemini').lower()
    model = vosk_path()
    return {
        'Weather': bool(env('OPENWEATHER_API_KEY')),
        f'AI ({provider})': not ai_config_error(),
        'Email': all(env(k) for k in ('SMTP_EMAIL', 'SMTP_PASSWORD', 'TEST_RECIPIENT')),
        'Offline model': model is not None and model.is_dir(),
        'Smart home': bool(env('HA_URL') and env('HA_TOKEN')),
    }
