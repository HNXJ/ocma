"""cases/jnwb/tools/validate_openscope_jnwb.py holds for one session and one probe; other files are refused before they are read."""
import sys
from pathlib import Path

import pytest

for package in ("h5py", "scipy", "jnwb"):
    pytest.importorskip(package)

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
from validate_openscope_jnwb import validate_session  # noqa: E402

LFP = Path("sub-649323_ses-1232959154_probe-1_ecephys.nwb")
OGEN = Path("sub-649323_ses-1232959154_ogen.nwb")


@pytest.mark.parametrize("lfp, ogen", [
    (Path("sub-632485_ses-1203581890_probe-1_ecephys.nwb"), OGEN),
    (Path("sub-649323_ses-1111111111_probe-1_ecephys.nwb"), OGEN),
    (Path("sub-649323_ses-1232959154_probe-0_ecephys.nwb"), OGEN),
    (LFP, Path("sub-649323_ses-1111111111_ogen.nwb")),
])
def test_files_of_another_session_or_probe_are_refused(lfp, ogen):
    with pytest.raises(ValueError, match="clock offset"):
        validate_session(lfp, ogen)


def test_the_right_names_are_accepted():
    with pytest.raises(FileNotFoundError):  # past the name check
        validate_session(LFP, OGEN)
