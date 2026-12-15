"""Resolve the public dataset without committing a large raw CSV."""
import hashlib
import io
import os
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EXPECTED_SHA256 = 'da21942c25a10a51a8842907ab01a8530b06232616b17d317441d592a20c4359'
URL = ('https://archive.ics.uci.edu/static/public/296/'
       'diabetes%2B130-us%2Bhospitals%2Bfor%2Byears%2B1999-2008.zip')


def data_path():
    """Prefer an explicit path, then ignored local data, then the legacy root CSV."""
    supplied = os.environ.get('BIOSTAT625_DATA')
    candidates = [Path(supplied)] if supplied else [HERE/'data'/'diabetic_data.csv', HERE.parent/'diabetic_data.csv']
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError('Run python -m lizi_revision.data_access, or set BIOSTAT625_DATA to the UCI CSV.')


def main():
    target = HERE/'data'/'diabetic_data.csv'
    if target.exists():
        payload = target.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            archive = response.read()
        with ZipFile(io.BytesIO(archive)) as zipped:
            members = [n for n in zipped.namelist() if Path(n).name == 'diabetic_data.csv']
            if len(members) != 1:
                raise ValueError('Expected exactly one diabetic_data.csv in the official archive')
            payload = zipped.read(members[0])
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        raise ValueError('Input checksum differs from the documented analysis input; verify the source before proceeding.')
    if not target.exists():
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(payload)
    print('Verified local UCI data at', target)


if __name__ == '__main__':
    main()
