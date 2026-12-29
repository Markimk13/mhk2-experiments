r"""Does the patcher still build the same bytes? The check for a change that must not change the
output: a refactoring of tools\patch_200cc.py or tools\mhk2patch\, a move of code or constants.

usage: build_identical.py record [--rev REV] [--version V]   store the baseline
       build_identical.py [check]                            build now and compare with it

record  builds every variant with the patcher as it is in the working tree (or, with --rev, as it
        is in that commit: `--rev HEAD` is the state before the uncommitted changes) and stores
        the SHA-256 of each output and the files themselves in builds\identical\base.
check   builds every variant again into builds\identical\now and compares. It prints one line per
        check and, for a listing that differs, the first line that does. Exit code 1 when
        anything differs.

The variants (each a run of the patcher's own command line, in its own process):

    std       no options
    hsall     --hs-version-all                release the plain release number (no -preN)
    factors   other class factors and pulls (--factor, --pull, --factor-250, --pull-250)

Each gives MHK2-XXL.exe, the text files of all languages and the --listing file. The version is pinned:
record stores the one it built with (default: the working tree's patch_version()), check builds
with the stored one, so a new commit (1.13-pre53 -> 1.13-pre54) changes nothing here.

Three more checks, for what a build does not run:

    commands  the commands that change a settings.dat (--unlock, --unlock-tuning, --lock,
              --physics60, --v11-data, --debug-hud, --player-name), each on a copy of the
              fixture: the file and the printed line; and the text of --help
    api       every name of the module patch_200cc that the baseline had is still there, with the
              same value (constants) or the same parameters (functions; more parameters with a
              default behind them are fine): the sandbox tools use them as P.NAME
    names     no function of the patcher reads a global name that its module does not have (a
              constant or helper that a moved function lost)

The patch-check skill's dumpbin comparison (build_check.sh) is a different check: it finds wrong
instruction bytes, this one finds any change.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# this folder's dis.py (the navigation over the game's disassembly) would hide Python's own dis
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != HERE]
import builtins                                     # noqa: E402
import concurrent.futures                           # noqa: E402
import contextlib                                   # noqa: E402
import dis                                          # noqa: E402
import hashlib                                      # noqa: E402
import importlib                                    # noqa: E402
import inspect                                      # noqa: E402
import io                                           # noqa: E402
import json                                         # noqa: E402
import shutil                                       # noqa: E402
import subprocess                                   # noqa: E402
import tarfile                                      # noqa: E402

sys.path.insert(0, HERE)
import paths                                        # noqa: E402

ROOT = os.path.join(paths.SANDBOX, "builds", "identical")
BASELINE = os.path.join(ROOT, "baseline.json")
TOOLS = os.path.dirname(paths.PATCHER)
VARIANTS = (            # name, the release number instead of the pinned version, more arguments
    ("std", False, []),
    ("hsall", False, ["--hs-version-all"]),
    ("release", True, []),
    ("factors", False, ["--factor", "1.4", "--pull", "1.2", "--factor-250", "1.6", "--pull-250", "2.5"]),
)
COMMANDS = (            # name, the arguments in front of the settings.dat
    ("unlock", ["--unlock"]),
    ("unlock-tuning", ["--unlock-tuning"]),
    ("lock", ["--lock"]),
    ("physics60", ["--physics60", "on"]),
    ("v11-data", ["--v11-data", "on"]),
    ("debug-hud", ["--debug-hud", "on"]),
    ("player-name", ["--player-name", "Tester"]),
)
FIXTURE = os.path.join(paths.SANDBOX, "fixtures", "settings.dat")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# -- the worker: one process per build, with the patcher of the given folder ------------------

def load(tools):
    sys.path.insert(0, tools)
    return importlib.import_module("patch_200cc")


def worker_build(tools, out, version, args):
    """The patcher's own main() with a pinned version."""
    P = load(tools)
    P.patch_version = lambda release=False: version     # main() reads the name from its own module
    listing = os.path.join(out, "listing.txt")
    sys.argv = ["patch_200cc.py", paths.original_exe(), out, "--listing", listing] + args
    P.main()
    with open(os.path.join(out, "MHK2-XXL.exe"), "rb") as f:
        if P.SIGNATURE_PREFIX + b" " + version.encode() + b"\0" not in f.read():
            raise SystemExit("the build does not carry the pinned version %s" % version)


def worker_commands(tools, folder):
    """Each command on a copy of the fixture: what the file holds then and what the command prints."""
    P = load(tools)
    os.environ["COLUMNS"] = "100"                   # argparse wraps the help to the terminal
    os.makedirs(folder, exist_ok=True)
    out = {}
    for name, args in COMMANDS + (("help", ["--help"]),):
        target = os.path.join(folder, name + ".dat")
        shutil.copyfile(FIXTURE, target)
        sys.argv = ["patch_200cc.py"] + args + ([target] if name != "help" else [])
        printed = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed):
                P.main()
        except SystemExit as e:                     # --help ends so
            if e.code:
                raise
        text = printed.getvalue().replace(target, "<file>")
        out[name] = "%s %s" % (sha(target)[:16], hashlib.sha256(text.encode()).hexdigest()[:16])
    print(json.dumps(out))


def canon(v):
    """A value as text, the same in every process (sets have no order of their own)."""
    if isinstance(v, (set, frozenset)):
        return "{%s}" % ",".join(sorted(canon(x) for x in v))
    if isinstance(v, dict):
        return "{%s}" % ",".join("%s:%s" % (canon(k), canon(x)) for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return "%s(%s)" % (type(v).__name__, ",".join(canon(x) for x in v))
    return repr(v)


def describe(v):
    if inspect.ismodule(v):
        return None
    if inspect.isclass(v):
        return "class"
    if callable(v):
        try:
            return "function%s" % inspect.signature(v)
        except (TypeError, ValueError):
            return "function()"
    return "%s %s" % (type(v).__name__, hashlib.sha256(canon(v).encode("utf-8", "backslashreplace")).hexdigest()[:16])


def patcher_modules(P):
    """The module patch_200cc and the modules of its package beside it."""
    tools = os.path.dirname(os.path.abspath(P.__file__))
    return [m for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and os.path.abspath(m.__file__).startswith(tools + os.sep)]


def undefined_globals(module):
    """(function, name) for every global a function of the module reads that the module lacks."""
    out = []

    def walk(code, top):
        if not top:
            for ins in dis.get_instructions(code):
                if ins.opname == "LOAD_GLOBAL" and ins.argval not in module.__dict__ \
                        and not hasattr(builtins, ins.argval):
                    out.append((code.co_name, ins.argval))
        for const in code.co_consts:
            if inspect.iscode(const):
                walk(const, False)
    with open(module.__file__, encoding="utf-8") as f:
        walk(compile(f.read(), module.__file__, "exec"), True)
    return sorted(set(out))


def worker_api(tools):
    P = load(tools)
    api = {}
    for name in dir(P):
        if not name.startswith("__"):
            d = describe(getattr(P, name))
            if d:
                api[name] = d
    missing = []
    for m in patcher_modules(P):
        missing += ["%s: %s reads %s" % (os.path.relpath(m.__file__, tools), fn, name)
                    for fn, name in undefined_globals(m)]
    print(json.dumps({"api": api, "names": missing, "version": P.patch_version(),
                      "release": P.patch_version(release=True)}))


# -- record and check ------------------------------------------------------------------------

def run_worker(*args):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--worker", *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("the patcher failed (%s):\n%s" % (" ".join(args[:1] + args[2:]), r.stdout + r.stderr))
    return r.stdout


def build_all(tools, folder, version, release):
    r"""Every variant into folder\<name>; returns {variant: {file: sha256}} and the api description."""
    shutil.rmtree(folder, ignore_errors=True)

    def one(variant):
        name, plain, args = variant
        out = os.path.join(folder, name)
        os.makedirs(out)
        run_worker("build", tools, out, release if plain else version, json.dumps(args))
        texts = os.path.join("data", "MK2")
        files = ["MHK2-XXL.exe", *(os.path.join(texts, f) for f in sorted(os.listdir(os.path.join(out, texts)))), "listing.txt"]
        return name, {f.replace(os.sep, "/"): sha(os.path.join(out, f)) for f in files}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        hashes = dict(pool.map(one, VARIANTS))
    api = json.loads(run_worker("api", tools))
    api["commands"] = json.loads(run_worker("commands", tools, os.path.join(folder, "commands")))
    return hashes, api


def tools_of_rev(rev):
    r"""tools\ of a commit, unpacked into builds\identical\rev."""
    folder = os.path.join(ROOT, "rev")
    shutil.rmtree(folder, ignore_errors=True)
    r = subprocess.run(["git", "archive", "--format=tar", rev, "tools"], cwd=paths.REPO, capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr.decode(errors="replace"))
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
        try:
            tar.extractall(folder, filter="data")
        except TypeError:                   # a Python without extraction filters
            tar.extractall(folder)
    return os.path.join(folder, "tools")


def record(argv):
    rev = version = None
    while argv:
        opt = argv.pop(0)
        if opt == "--rev" and argv:
            rev = argv.pop(0)
        elif opt == "--version" and argv:
            version = argv.pop(0)
        else:
            raise SystemExit(__doc__)
    os.makedirs(ROOT, exist_ok=True)
    tools = tools_of_rev(rev) if rev else TOOLS
    try:
        here = json.loads(run_worker("api", TOOLS))    # the version comes from the working tree
    except SystemExit:
        if not rev:
            raise
        # the working tree's patcher does not load (a change half done): the commit's own numbers.
        # Its copy is outside the repository, so it knows only the release number.
        here = json.loads(run_worker("api", tools))
        here["version"] = here["release"] + "-pre1"
    version = version or here["version"]
    hashes, api = build_all(tools, os.path.join(ROOT, "base"), version, here["release"])
    again, _ = build_all(tools, os.path.join(ROOT, "now"), version, here["release"])
    if again != hashes:
        raise SystemExit("two builds of the same code differ: the patcher's output depends on the run")
    if rev:
        rev = subprocess.run(["git", "rev-parse", "--short", rev], cwd=paths.REPO, capture_output=True,
                             text=True).stdout.strip()
    with open(BASELINE, "w", encoding="utf-8") as f:
        json.dump({"from": rev or "working tree", "version": version, "release": here["release"],
                   "hashes": hashes, "api": api["api"], "commands": api["commands"]}, f, indent=1, sort_keys=True)
    print("baseline from %s: version %s / %s, %d variants, %d names of patch_200cc"
          % (rev or "the working tree", version, here["release"], len(hashes), len(api["api"])))
    for name, files in sorted(hashes.items()):
        print("  %-8s %s" % (name, "  ".join(h[:12] for _, h in sorted(files.items()))))
    if api["names"]:
        print("  names: %d functions read a global their module lacks, e.g. %s" % (len(api["names"]), api["names"][0]))


def parameters(description):
    """["name", "name=default", ...] of a function's description."""
    inner = description[len("function("):-1]
    out, depth, cur = [], 0, ""
    for c in inner:
        if c == "," and not depth:
            out.append(cur.strip())
            cur = ""
            continue
        depth += c in "([{"
        depth -= c in ")]}"
        cur += c
    return out + ([cur.strip()] if cur.strip() else [])


def same_api(before, now):
    """A value must be the same; a function may have got more parameters with a default behind
    the ones it had (every call that worked before still works)."""
    if before == now:
        return True
    if not (before.startswith("function(") and now.startswith("function(")):
        return False
    old, new = parameters(before), parameters(now)
    return new[:len(old)] == old and all("=" in p for p in new[len(old):])


def first_difference(a, b):
    with open(a, encoding="utf-8", errors="replace") as fa, open(b, encoding="utf-8", errors="replace") as fb:
        la, lb = fa.read().split("\n"), fb.read().split("\n")
    for n, (x, y) in enumerate(zip(la, lb), 1):
        if x != y:
            return "line %d\n      baseline: %s\n      now:      %s" % (n, x[:150], y[:150])
    return "%d lines against %d" % (len(la), len(lb))


def check():
    if not os.path.exists(BASELINE):
        raise SystemExit("no baseline: run `build_identical.py record` with the code before the change "
                         "(or `record --rev HEAD`)")
    with open(BASELINE, encoding="utf-8") as f:
        base = json.load(f)
    hashes, api = build_all(TOOLS, os.path.join(ROOT, "now"), base["version"], base["release"])
    bad = 0
    for name, files in sorted(base["hashes"].items()):
        differ = [f for f, h in sorted(files.items()) if hashes.get(name, {}).get(f) != h]
        bad += len(differ)
        print("  %-8s %s" % (name, "identical" if not differ else "DIFFERENT: " + ", ".join(differ)))
        if "listing.txt" in differ:
            print("    listing: " + first_difference(os.path.join(ROOT, "base", name, "listing.txt"),
                                                    os.path.join(ROOT, "now", name, "listing.txt")))
    differ = sorted(n for n, h in base.get("commands", {}).items() if api["commands"].get(n) != h)
    bad += len(differ)
    print("  %-8s %s" % ("commands", "identical" if not differ else "DIFFERENT: " + ", ".join(differ)))
    gone = sorted(n for n in base["api"] if n not in api["api"])
    changed = sorted(n for n in base["api"] if n in api["api"] and not same_api(base["api"][n], api["api"][n]))
    wider = sorted(n for n in base["api"] if n in api["api"] and api["api"][n] != base["api"][n] and n not in changed)
    new = sorted(n for n in api["api"] if n not in base["api"])
    bad += len(gone) + len(changed) + len(api["names"])
    print("  %-8s %d names of patch_200cc as before%s%s%s"
          % ("api", len(base["api"]) - len(gone) - len(changed),
             ", MISSING: " + " ".join(gone) if gone else "",
             ", CHANGED: " + " ".join("%s (%s -> %s)" % (n, base["api"][n], api["api"][n]) for n in changed)
             if changed else "", ", %d new" % len(new) if new else ""))
    for n in wider:
        print("           more parameters: %s%s" % (n, api["api"][n][len("function"):]))
    print("  %-8s %s" % ("names", "every global a function reads exists" if not api["names"]
                         else "MISSING: " + "; ".join(api["names"])))
    print("%s (baseline from %s, version %s / %s)"
          % ("identical" if not bad else "%d DIFFERENCES" % bad, base["from"], base["version"], base["release"]))
    return 1 if bad else 0


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["--worker"]:
        if argv[1] == "build":
            worker_build(argv[2], argv[3], argv[4], json.loads(argv[5]))
        elif argv[1] == "commands":
            worker_commands(argv[2], argv[3])
        else:
            worker_api(argv[2])
        return 0
    if argv[:1] == ["record"]:
        record(argv[1:])
        return 0
    if argv in ([], ["check"]):
        return check()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
