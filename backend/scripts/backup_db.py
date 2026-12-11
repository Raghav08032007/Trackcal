"""Database backups and the restore drill (Phase 20).

    python scripts/backup_db.py                  # dump the database (and the uploads folder) into BACKUP_DIR, keep the newest 14
    python scripts/backup_db.py --restore-check  # load the newest dump into a scratch database and compare every table's rows

Run the backup daily and the restore check at least monthly (the launch room warns after 31 days). The dump is consistent
(--single-transaction) and compressed; a .sha256 file sits next to it so a damaged copy is caught before a restore. The
password goes to mysqldump through its environment, never on the command line, and nothing here prints a secret.
Copy BACKUP_DIR off the server (another region or provider): a backup on the same disk is not a backup.
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
WINDOWS_BIN = Path('C:/Program Files/MySQL/MySQL Server 8.0/bin')


def tool(name):
    found = os.getenv(name.upper().replace('.', '_')) or shutil.which(name) or (str(WINDOWS_BIN / f'{name}.exe') if (WINDOWS_BIN / f'{name}.exe').is_file() else None)
    if not found: sys.exit(f'{name} was not found: install the MySQL client tools or set {name.upper()}.')
    return found


def connection(target=False):
    """The live database, or (target=True) where the restore drill loads the dump: RESTORE_DB_HOST/PORT/USER/PASSWORD, each
    falling back to the live one. A separate server is best: the app's own user should not be able to create databases."""
    get = lambda k, d=None: (os.getenv('RESTORE_' + k) if target else None) or os.getenv(k, d)
    return [f'--host={get("DB_HOST", "localhost")}', f'--port={get("DB_PORT", "3306")}', f'--user={get("DB_USER")}']


def env(target=False):
    password = os.environ['RESTORE_DB_PASSWORD'] if target and 'RESTORE_DB_PASSWORD' in os.environ else os.environ['DB_PASSWORD']  # may be empty
    return {**os.environ, 'MYSQL_PWD': password}


def counts(database, target=False):
    out = subprocess.run([tool('mysql'), *connection(target), '--batch', '--skip-column-names', '-e',
                          f"SELECT table_name FROM information_schema.tables WHERE table_schema='{database}' AND table_type='BASE TABLE'"],
                         env=env(target), capture_output=True, text=True, check=True).stdout.split()
    if not out: return {}
    query = ' UNION ALL '.join(f"SELECT '{t}', COUNT(*) FROM `{database}`.`{t}`" for t in out)
    rows = subprocess.run([tool('mysql'), *connection(target), '--batch', '--skip-column-names', '-e', query], env=env(target), capture_output=True, text=True, check=True).stdout
    return {line.split('\t')[0]: int(line.split('\t')[1]) for line in rows.splitlines() if '\t' in line}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): h.update(block)
    return h.hexdigest()


def backup(folder: Path, keep: int):
    database = os.environ['DB_NAME']
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    target = folder / f'{database}-{stamp}.sql.gz'
    manifest = {'database': database, 'at': stamp, 'tables': counts(database)}
    dump = subprocess.Popen([tool('mysqldump'), *connection(), '--single-transaction', '--routines', '--triggers', '--no-tablespaces',
                             '--set-gtid-purged=OFF', '--default-character-set=utf8mb4', database], env=env(), stdout=subprocess.PIPE)
    with gzip.open(target, 'wb', compresslevel=6) as out: shutil.copyfileobj(dump.stdout, out)
    if dump.wait() != 0:
        target.unlink(missing_ok=True); sys.exit('mysqldump failed; no backup was written.')
    uploads = Path(os.getenv('LOCAL_STORAGE_PATH', './uploads'))
    if uploads.is_dir() and any(uploads.iterdir()):
        with tarfile.open(folder / f'uploads-{stamp}.tar.gz', 'w:gz') as tar: tar.add(uploads, arcname='uploads')
    manifest['sha256'] = sha256(target); manifest['bytes'] = target.stat().st_size
    (folder / f'{database}-{stamp}.json').write_text(json.dumps(manifest, indent=1))
    (folder / f'{database}-{stamp}.sql.gz.sha256').write_text(manifest['sha256'] + '\n')
    for old in sorted(folder.glob(f'{database}-*.sql.gz'))[:-keep]:
        for extra in (old, old.with_name(old.name + '.sha256'), old.with_name(old.name.replace('.sql.gz', '.json'))): extra.unlink(missing_ok=True)
    for old in sorted(folder.glob('uploads-*.tar.gz'))[:-keep]: old.unlink(missing_ok=True)
    print(f'Backup written: {target.name} ({manifest["bytes"] / 1e6:.1f} MB, {len(manifest["tables"])} tables, {sum(manifest["tables"].values())} rows).')
    return target


def restore_check(folder: Path):
    database = os.environ['DB_NAME']
    dumps = sorted(folder.glob(f'{database}-*.sql.gz'))
    if not dumps: sys.exit('No backup to check. Run this script without --restore-check first.')
    newest = dumps[-1]
    manifest = json.loads(newest.with_name(newest.name.replace('.sql.gz', '.json')).read_text())
    if sha256(newest) != manifest['sha256']: sys.exit(f'{newest.name} is damaged: its checksum does not match.')
    scratch = os.getenv('RESTORE_DB_NAME', f'{database}_restore_check')
    if scratch == database and not os.getenv('RESTORE_DB_HOST'): sys.exit('The restore target must not be the live database.')
    mysql = [tool('mysql'), *connection(True)]
    made = subprocess.run([*mysql, '-e', f'DROP DATABASE IF EXISTS `{scratch}`; CREATE DATABASE `{scratch}` CHARACTER SET utf8mb4'], env=env(True), capture_output=True, text=True)
    if made.returncode != 0:
        sys.exit(f'Could not make the scratch database {scratch}. Point RESTORE_DB_HOST/PORT/USER/PASSWORD at a server where that user may '
                 f'create databases (best: a separate one), or create {scratch} there yourself and grant the user all rights on it.')
    started = datetime.now(timezone.utc)
    try:
        load = subprocess.Popen([*mysql, '--default-character-set=utf8mb4', scratch], env=env(True), stdin=subprocess.PIPE)
        with gzip.open(newest, 'rb') as src: shutil.copyfileobj(src, load.stdin)
        load.stdin.close()
        if load.wait() != 0: sys.exit('The restore failed: the dump did not load.')
        restored = counts(scratch, True)
    finally:
        subprocess.run([*mysql, '-e', f'DROP DATABASE IF EXISTS `{scratch}`'], env=env(True), check=False)
    expected = manifest['tables']
    missing = sorted(set(expected) - set(restored))
    different = sorted(t for t in expected if t in restored and restored[t] != expected[t])
    result = {'backup': newest.name, 'checked_at': started.isoformat(), 'tables': len(expected), 'rows': sum(expected.values()),
              'missing_tables': missing, 'different_counts': different, 'seconds': round((datetime.now(timezone.utc) - started).total_seconds(), 1),
              'ok': not missing and not different}
    (folder / 'last-restore-check.json').write_text(json.dumps(result, indent=1))
    print(f'Restore check {"passed" if result["ok"] else "FAILED"}: {result["tables"]} tables, {result["rows"]} rows, {result["seconds"]} s'
          + (f'; missing {missing}' if missing else '') + (f'; different {different}' if different else ''))
    if not result['ok']: sys.exit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--restore-check', action='store_true')
    parser.add_argument('--keep', type=int, default=14)
    args = parser.parse_args()
    folder = Path(os.getenv('BACKUP_DIR', './runtime/backups'))
    restore_check(folder) if args.restore_check else backup(folder, args.keep)
