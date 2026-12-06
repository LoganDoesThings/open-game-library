"""Optional Azahar high-level audio marker for user-selected 3DS homebrew."""
import hashlib
import os
import tempfile
from pathlib import Path


def homebrew_audio_marker(root, game):
    """Locate the marker in Azahar's per-game SD directory, never outside saves."""
    game = Path(game)
    if game.suffix.lower() != '.3dsx' or not game.is_file():
        raise ValueError('Choose an existing 3DS homebrew .3dsx file.')
    base = (Path(root) / 'saves').resolve()
    identity = hashlib.sha256(os.fsencode(str(game.absolute()))).hexdigest()[:20]
    marker = base / identity / 'Azahar' / 'sdmc' / '3ds' / 'dspfirm.cdc'
    if not marker.resolve().is_relative_to(base):
        raise ValueError('The audio marker path is outside the save directory.')
    return marker


def create_homebrew_audio_marker(root, game):
    """Create an optional zero-filled marker exclusively; preserve existing files."""
    marker = homebrew_audio_marker(root, game)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker = homebrew_audio_marker(root, game)
    # Publish a complete marker exclusively, as for other Savepoint imports.
    # Hard-link creation refuses existing files and symlinks, including dangling
    # symlinks. This marker is not a console firmware dump.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.savepoint-dsp-', dir=marker.parent, delete=False) as output:
            temporary = Path(output.name)
            output.write(bytes(32768))
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, marker)
    except FileExistsError as exc:
        raise FileExistsError('An audio file already exists; it was not replaced.') from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return marker


def missing_homebrew_audio_marker(core_name, game, save_dir, received):
    """Suggest an optional test only for silent Azahar .3dsx runs."""
    if received or b'azahar' not in (core_name or b'').lower() or Path(game).suffix.lower() != '.3dsx':
        return False
    return not (Path(save_dir) / 'Azahar' / 'sdmc' / '3ds' / 'dspfirm.cdc').is_file()
