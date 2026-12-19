"""Beget shared hosting boot: audited filesystem layout, settings never in public_html."""
import json
import os
import re
import stat
import sys
from pathlib import Path

APP=Path(__file__).resolve().parents[2]
SITE=APP.parent
PRIVATE=SITE/'private'
CONF=PRIVATE/'config.json'
DATA=PRIVATE/'data'
PUBLIC=SITE/'public_html'
DOMAIN=re.compile(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$')

class ConfigError(RuntimeError):
    """Fixed messages only. Do not include settings values in errors."""

def secure_dir(path,make=False):
    if make:
        try:path.mkdir(mode=0o700)
        except FileExistsError:pass
    try:s=path.lstat()
    except OSError:raise ConfigError('Нет закрытой папки конфигурации или данных.') from None
    if not stat.S_ISDIR(s.st_mode) or s.st_mode & 0o077 or s.st_uid!=os.geteuid():
        raise ConfigError('Закрытые папки должны быть обычными папками владельца процесса с правами 0700.')

def read_settings():
    try:
        # Nonblocking for file types such as pipes. Do not follow symlinks.
        fd=os.open(CONF,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except OSError:raise ConfigError('Нет закрытого файла private/config.json.') from None
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid!=os.geteuid() or s.st_nlink!=1:
            raise ConfigError('Нужен обычный private/config.json владельца процесса с правами 0600.')
        data=f.read(16385)
    if len(data)>16384:raise ConfigError('Файл настроек слишком большой.')
    try:out=json.loads(data)
    except (ValueError,UnicodeError,RecursionError):raise ConfigError('Файл private/config.json должен быть корректным JSON.') from None
    if not isinstance(out,dict):raise ConfigError('Файл настроек должен содержать объект JSON.')
    allowed={'public_host','storefront_bot_token','operator_ids','order_bot_token','admin_chat_id','notify_enabled'}
    if set(out)-allowed:raise ConfigError('В файле настроек есть неизвестные параметры.')
    return out

def configure():
    if sys.version_info<(3,11):raise ConfigError('Нужен Python 3.11 или новее.')
    if not PUBLIC.is_dir() or PUBLIC.is_symlink() or APP.is_relative_to(PUBLIC.resolve()) or APP.name!='syromania-v3':
        raise ConfigError('Распакуйте приложение рядом с public_html в папку syromania-v3, а не в web-каталог.')
    secure_dir(PRIVATE)
    settings=read_settings()
    host=settings.get('public_host','')
    if not isinstance(host,str) or not DOMAIN.fullmatch(host) or host.endswith('.beget.tech'):
        raise ConfigError('Укажите собственный HTTPS-домен сайта вместо технического *.beget.tech.')
    def field(name):
        x=settings.get(name,'')
        if not isinstance(x,str) or x.strip()!=x or len(x)>4096:raise ConfigError('Некорректный формат одного из полей настроек.')
        return x
    bot=field('storefront_bot_token'); ops=field('operator_ids')
    orders=field('order_bot_token');chat=field('admin_chat_id')
    if not bot or not ops:raise ConfigError('Требуются токен отдельного бота и Telegram ID операторов.')
    enabled=settings.get('notify_enabled',False)
    if type(enabled) is not bool:raise ConfigError('notify_enabled должен быть true или false.')
    secure_dir(DATA,make=True)
    env={'APP_MODE':'telegram','DATA_DIR':str(DATA),'STOREFRONT_BOT_TOKEN':bot,'OPERATOR_IDS':ops,
         'ORDER_BOT_TOKEN':orders,'ADMIN_CHAT_ID':chat,'NOTIFY_ENABLED':'1' if enabled else '0',
         'PYTHONDONTWRITEBYTECODE':'1'}
    os.environ.update(env)
    sys.dont_write_bytecode=True
    return host
