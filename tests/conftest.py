import copy
import os

import pytest

from rsec.data import load_rows


@pytest.fixture
def samples():
    return copy.deepcopy(list(load_rows("data/samples/defensive.jsonl")))


@pytest.fixture
def make_symlink():
    def create(link, target, *, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except OSError as exc:
            if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                pytest.skip("Windows denies creation of this symlink (WinError 1314)")
            raise

    return create
