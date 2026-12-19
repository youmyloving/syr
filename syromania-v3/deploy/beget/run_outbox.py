"""One-shot CronTab worker. Linux file lock; no daemon, no HTTP send endpoint."""
import fcntl
import os
import signal
import stat
import sys
from pathlib import Path
from contextlib import closing

class Deadline(BaseException):
    pass
def _deadline(_signum,_frame):
    raise Deadline()
def drain_once(lock_path,send_next,limit=20,seconds=35):
    """Drain at most limit rows under a process lock and an absolute Linux alarm."""
    fd=os.open(lock_path,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode & 0o077 or s.st_nlink!=1:
            raise ValueError('Некорректный файл блокировки очереди.')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 'busy',0
        # A stale file is expected; the kernel releases locks when processes stop.
        # Never unlink the inode, otherwise concurrent workers could lock different files.
        old=signal.signal(signal.SIGALRM,_deadline)
        signal.setitimer(signal.ITIMER_REAL,seconds)
        try:
            n=0
            while n<limit and send_next():n+=1
            return 'complete',n
        except Deadline:return 'deadline',n
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
            signal.signal(signal.SIGALRM,old)
    finally:os.close(fd)

def main():
    from site_config import APP,DATA,configure,ConfigError
    try:configure()
    except ConfigError as exc:
        print(str(exc),file=sys.stderr);return 2
    sys.path.insert(0,str(APP))
    # Refuse to send unless configuration has explicitly enabled notifications.
    if os.environ.get('NOTIFY_ENABLED')!='1':
        print('Уведомления отключены.');return 0
    import server
    try:
        with closing(server.conn()) as db:
            status,count=drain_once(DATA/'notify.lock',lambda:server.send_one(db))
    except (OSError,ValueError):
        print('Не удалось запустить очередь. Проверьте права на папку данных.',file=sys.stderr);return 2
    print(f'Очередь: {status}; обработано: {count}.')
    return 0
if __name__=='__main__':sys.exit(main())
