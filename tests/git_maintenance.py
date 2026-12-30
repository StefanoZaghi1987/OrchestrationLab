"""The tests keep Git from its background maintenance in the repositories that they make.

A recent Git starts `git maintenance run --auto --detach` after a commit, a fetch, a merge or
a clone: a process that the caller does not wait for. In a temporary repository it repacks,
and while the test removes the folder it writes under `.git/objects`, so the removal fails
with "Directory not empty". The setting turns that start off. `GIT_CONFIG_COUNT` needs
Git 2.31, the oldest Git that the project works with.
"""

import os

SETTINGS = {
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "maintenance.auto",
    "GIT_CONFIG_VALUE_0": "false",
}


def quiet(test):
    """Put the setting in the environment of the test process for the time of one case.

    The git of the tests and the git of the launcher both inherit this environment, so both
    start no maintenance in a temporary repository.
    """
    saved = {key: os.environ.get(key) for key in SETTINGS}
    os.environ.update(SETTINGS)
    test.addCleanup(restore, saved)


def restore(saved):
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
