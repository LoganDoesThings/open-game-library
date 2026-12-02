"""Import a user-prepared Wii SD image into a game's isolated save folder."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile


def wii_sd_path(root, game):
    identity = hashlib.sha256(os.fsencode(str(Path(game).absolute()))).hexdigest()[:20]
    base = (Path(root) / 'saves').resolve()
    dest = base / identity / 'User' / 'Load' / 'WiiSD.raw'
    if not dest.resolve().is_relative_to(base):
        raise ValueError('Wii SD destination is outside the save directory.')
    return dest


def import_wii_sd(root, game, source):
    source = Path(source)
    if not Path(game).is_file() or not source.is_file():
        raise ValueError('Choose an existing game and SD image.')
    with source.open('rb') as image:
        header = image.read(512)
    if len(header) < 512 or header[510:512] != b'\x55\xaa':
        raise ValueError('The SD image does not have a recognized boot-sector signature.')
    destination = wii_sd_path(root, game)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination = wii_sd_path(root, game)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('The game already has an SD image; it was not replaced.')
    temporary = None
    try:
        with source.open('rb') as src, tempfile.NamedTemporaryFile(prefix='.savepoint-sd-', dir=destination.parent, delete=False) as dst:
            temporary = Path(dst.name)
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        os.link(temporary, destination)
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
