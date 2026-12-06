"""The version of the patch."""
import os

# Version: the last release is PATCH_RELEASE (tagged v<release> in the repositories). Builds in
# between carry the next release's number with "-preN" (1.10-pre5 = the fifth commit after
# release 1.9); a release has two digits, raises the second one and drops the suffix
# (make_release.py builds with release=True). After a release: set PATCH_RELEASE to it and tag
# that commit v<release>.
PATCH_RELEASE = "1.13"


def patch_version(release=False):
    """1.10-preN while working (the next release, N = commits since tag v1.9 plus the one this
    build goes into), the plain release number (1.10) with release=True. Only a checkout of the
    repository (the one with the sandbox in .claude) counts commits; a copy of the patcher
    anywhere else, such as the one in the release zips, builds the release number."""
    major, minor = PATCH_RELEASE.split(".")
    next_release = "%s.%d" % (major, int(minor) + 1)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # tools
    if release or not os.path.isdir(os.path.join(here, "..", ".claude", "sandbox")):
        return next_release
    import subprocess
    try:
        out = subprocess.run(["git", "rev-list", "--count", "v%s..HEAD" % PATCH_RELEASE],
                             cwd=here, capture_output=True, text=True)
        if out.returncode == 0:
            return "%s-pre%d" % (next_release, int(out.stdout.strip()) + 1)
    except OSError:
        pass
    return next_release + "-pre"


PATCH_VERSION = patch_version(release=True)   # the next release: README / CHANGELOG and the release zips' names
