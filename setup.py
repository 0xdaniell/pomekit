"""python3 setup.py HOME [XCODE.xip]: what `pomekit setup` runs. Every step is skipped when its result is there already,
so running it again repairs or updates. Apple's files come from Apple (iOS) and from the owner's own download (the SDK)."""
import filecmp
import hashlib
import importlib.machinery
import importlib.util
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

loader = importlib.machinery.SourceFileLoader("pomekit", str(Path(__file__).resolve().parent / "pomekit"))
sys.dont_write_bytecode = True
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("pomekit", loader))
loader.exec_module(m)
HOME, V = Path(sys.argv[1]), m.X86SIM
APP, OWNER = f"/work/data/app/{V}", "1000:1000"
BOX = "pomekit-setup"


def step(text):
    m.say(f"[{time.strftime('%H:%M')}] {text}")


def root(script, *mounts, image="pomekit:base"):
    """A shell as the container's root, with folders of HOME: for the files that belong to the phones' user"""
    m.docker("run", "--rm", "--entrypoint", "sh", *[a for x in mounts for a in ("-v", x)], image, "-euc", script)


def box(*mounts, env=()):
    """A container with a phone's files, all of them writable"""
    m.docker("rm", "-f", BOX, check=False)
    m.docker("run", "-d", "--name", BOX, "--init", "--user", OWNER, "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
             "--security-opt", f"seccomp={m.seccomp()}", "--memory", "8g", "--memory-swap", "8g", "--shm-size", "1g", "--device", "/dev/dri/renderD128",
             "--tmpfs", "/run/user/1000:size=512m,mode=700,uid=1000,gid=1000", "--tmpfs", "/work/tmp:size=1g,uid=1000,gid=1000",
             "-v", f"{HOME}/x86sim:/work/data/app:ro", "-v", f"{HOME}/runtimes:/work/data/runtimes", "-v", f"{HOME}/aot:/work/cache/{m.AOT}",
             "-v", f"{HOME}/ocr:/work/.cache/x86sim/ocr", "-v", f"{HOME}/angels:/pomekit/angels:ro", *[a for x in mounts for a in ("-v", x)],
             *[a for e in env for a in ("-e", e)], "pomekit:base", "sleep", "infinity")


def x(*a, **kw):
    r = m.docker("exec", BOX, "x86sim", *a, check=False, **kw)
    if r.returncode:
        raise m.Fail(f"x86sim {' '.join(a[:3])}: {((r.stdout or '') + (r.stderr or '')).strip()[-1500:]}")
    return r.stdout or ""


def images():
    for target, tag in (("phone", "pomekit:base"), ("dev", "pomekit:dev")):
        m.docker("build", "-q", "--target", target, "--label", "pomekit=image", "--build-arg", f"X86SIM_VERSION={V}", "-t", tag, m.SRC / "image")


def x86sim():
    if (HOME / "x86sim" / V / ".complete").exists():
        return
    step(f"x86Sim {V}")
    stage = m.wipe_dir(HOME / "stage")
    img = stage / "x86sim.AppImage"
    subprocess.run(["curl", "-fsSL", "--retry", "5", "-o", img, m.X86SIM_URL], check=True)
    with open(img, "rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != m.X86SIM_SHA:
            shutil.rmtree(stage)
            raise m.Fail("the download is not the release pomekit knows; it was deleted")
    img.chmod(0o755)
    # Its launcher unpacks what it needs of itself into X86SIM_DATA/app; the rest, a second copy of it all, goes
    root(f"umask 022; cd /stage; ./x86sim.AppImage --appimage-extract >/dev/null; mkdir data; chown -R {OWNER} .",
         f"{stage}:/stage")
    m.docker("run", "--rm", "--user", OWNER, "-v", f"{stage}:/stage", "-e", "HOME=/stage/data", "-e", "X86SIM_DATA=/stage/data",
             "-e", "X86SIM_ROOT=/stage/data", "-e", "X86SIM_CACHE=/stage/data/cache", "-e", "APPDIR=/stage/squashfs-root",
             "pomekit:base", "/stage/squashfs-root/AppRun", "--version")
    root(f"mv /stage/data/app/{V} /to/{V}; chown -R {OWNER} /to; rm -rf /stage/*", f"{stage}:/stage", f"{HOME}/x86sim:/to")
    stage.rmdir()


def fetch_runtime():
    for attempt in range(3):
        try:
            return x("runtime", "fetch", m.IOS)
        except m.Fail as error:
            if attempt == 2 or not any(f"curl: ({code})" in str(error) for code in (6, 7, 18, 28, 35, 52, 55, 56, 92)):
                raise
            step("runtime download interrupted, resuming from the partial archive")
            time.sleep(2 ** (attempt + 1))


def translated():
    # A partial run leaves a lock, stubs and chunks before a usable image exists.
    aot = HOME / "aot"
    try:
        progress = json.loads((aot / "aot/progress.json").read_text())
        return (progress.get("state") == "done" and not progress.get("failed")
                and any(p.stat().st_size > 0 for p in aot.glob("*.aot")))
    except (OSError, ValueError, AttributeError):
        return False


def runtime():
    rt = f"/work/data/runtimes/{m.RUNTIME}"
    if not (HOME / "runtimes" / m.RUNTIME / "RuntimeRoot/System/Library").is_dir():
        step("iOS 27.2 from Apple: 8.3 GB, then unpacked (15 to 40 minutes)")
        mounts = []
        if downloads := os.environ.get("POMEKIT_DOWNLOADS"):
            # A dedicated directory on a second disk can also hold a partial download from a previous run.
            folder = Path(downloads).expanduser().resolve() / m.RUNTIME / "download"
            folder.mkdir(parents=True, exist_ok=True)
            if folder.is_symlink() or folder.parent.is_symlink():
                raise m.Fail(f"download directory must be a real directory: {folder}")
            root(f"mkdir -p /r/{m.RUNTIME}/download; chown {OWNER} /r/{m.RUNTIME} /dl",
                 f"{HOME}/runtimes:/r", f"{folder}:/dl")
            mounts = [f"{folder}:{rt}/download"]
        box(*mounts)
        fetch_runtime()
        m.docker("rm", "-f", BOX, check=False)
        root(f"cd /r/{m.RUNTIME} && rm -rf download decrypted bundle", f"{HOME}/runtimes:/r")
    if not any((HOME / "angels").glob("*.plist")):
        shutil.copytree(HOME / "runtimes" / m.RUNTIME / "RuntimeRoot/System/Library/LaunchAngels", HOME / "angels", dirs_exist_ok=True,
                        ignore=lambda d, names: [n for n in names if not n.endswith(".plist")])
    if not translated():
        step("Apple's code, translated for this CPU (1 to 6 minutes)")
        box()
        x("aot", "update")
        if not translated():
            raise m.Fail("translation did not finish. Check aot/aot/progress.json in the data directory and retry pomekit setup")


def bake():
    """pomekit:phone, an iPhone that has booted once: a new one then starts in seconds, not in a minute and a half"""
    recipe = hashlib.sha256(f"{V} {m.IOS} {m.DROP} {inspect.getsource(bake)} {(m.SRC / 'image/Dockerfile').read_text().split('AS dev')[0]} {(m.SRC / 'image/x86sim').read_text()}".encode()).hexdigest()[:12]
    if m.docker("image", "inspect", "-f", '{{index .Config.Labels "pomekit.recipe"}}', "pomekit:phone", check=False).stdout.strip() == recipe:
        return
    step("the iPhone's first boot (3 minutes)")
    box(env=[f"A64_DROP={m.DROP}"])
    x("device", "create", "--model", "iPhone 17 Pro", "phone")
    x("--phone", "phone", "fidelity", "high")
    x("aot", "--device", "/work/data/var/device-a64-phone", "features", "preset", "lean")
    # Darling copies its 13,700 files one durable link at a time, 20 a second on ZFS. It keeps those already there.
    copy = threading.Thread(target=m.docker, kwargs={"check": False}, args=("exec", BOX, "sh", "-c",
        "umask 022; to=/work/cache/a64prefix-phone; until [ -e $to/.darling-prefix ]; do sleep 0.1; done; "
        "tar -C $X86SIM_APP/darling/libexec/darling/ -cf - . | tar -C $to -xpf -"), daemon=True)
    copy.start()
    x("start", "phone")
    x("--phone", "phone", "wait", "home", "240")
    copy.join()
    m.docker("exec", BOX, "x86sim", "--phone", "phone", "wait-for", "pomekit", "--timeout", "1", check=False)   # fetches the text reader's models
    time.sleep(30)      # what iOS does once after its first boot
    x("stop", "phone")
    m.docker("exec", BOX, "sh", "-c", "rm -rf /work/cache/abrt-* /work/cache/*.prev /work/cache/*.log")
    m.docker("commit", "--change", f"LABEL pomekit=image pomekit.recipe={recipe}", "--change", "ENV A64_DROP=", BOX, "pomekit:phone")


def install_swiftbuild():
    """The upstream package smoke test can pass without the Xcode project builder."""
    driver = m.swiftbuild(HOME)
    step("Swift Build for Xcode projects")
    log = HOME / "setup.log"
    if (m.dev("x86sim", "dev", "setup", "swiftbuild", cwd="/root", log=log).returncode
            or not os.access(driver, os.X_OK)):
        raise m.Fail(f"Swift Build installation failed. Retry pomekit setup --xip XCODE.xip:\n{m.tail(log)}")
    # Swift Build's driver starts it through bubblewrap, only to have /bin/sh be bash. The image has that; a container
    # without privileges refuses the rest.
    for f in driver.parent.glob("libexec/sweetpad/bwrap"):
        f.write_text('#!/bin/bash\nwhile (( $# )) && [[ $1 != -- ]]; do shift; done\n'
                     '(( $# > 1 )) || { echo "expected bwrap -- COMMAND" >&2; exit 2; }\nshift; exec "$@"\n')


def cache_actool(actool, built):
    """Keep one executable and the stamp from the same SDK. x86Sim checks both before a rebuild."""
    built.parent.mkdir(parents=True, exist_ok=True)
    if not built.exists() or not built.samefile(actool):
        built.unlink(missing_ok=True)
        os.link(actool, built)
    source, dest = actool.with_name("actool.stamp"), built.parent.parent / "stamp"
    if source.is_file():
        if not dest.is_file() or dest.read_bytes() != source.read_bytes():
            shutil.copyfile(source, dest)


def toolchain(xip):
    stamp = HOME / "dev/.pomekit"
    sdk = HOME / "dev/.swiftpm/swift-sdks/darwin.artifactbundle"
    actool = sdk / "Developer/Platforms/iPhoneSimulator.platform/Developer/usr/bin/actool"
    built = HOME / "dev/.cache/omarchy-apple-dev/actool-build/release/actool"
    current = stamp.read_text().strip() if stamp.exists() else ""
    identity = current
    if not xip and not stamp.exists():
        return step("no toolchain yet: pomekit setup --xip XCODE.xip adds it")
    if xip:
        xip = Path(xip).resolve()
        if not xip.is_file():
            raise m.Fail(f"{xip} is no file")
        with open(xip, "rb") as f:
            identity = f"{xip.stem} {hashlib.file_digest(f, 'sha256').hexdigest()[:12]} x86sim {V}"
    if (current == identity and current.endswith(f"x86sim {V}") and m.XCTEST.is_dir()
            and actool.is_file() and built.is_file()
            and (built.samefile(actool) or filecmp.cmp(actool, built, shallow=False))):
        if not os.access(m.swiftbuild(HOME), os.X_OK):
            install_swiftbuild()
        cache_actool(actool, built)
        return step("toolchain already installed")
    if xip:
        stamp.unlink(missing_ok=True)  # an interruption must not mark the partial installation as usable
        step("Swift and the iOS SDK (18 minutes)")
        log = HOME / "setup.log"
        log.write_text("")
        for a in (["sdk", "--xip", f"/xip/{xip.name}"], [], ["cocoapods"]):
            if m.dev("x86sim", "dev", "setup", *a, mounts=[f"{xip.parent}:/xip:ro"], cwd="/root", log=log).returncode:
                raise m.Fail(f"x86sim dev setup {' '.join(a[:1])} failed:\n{m.tail(log)}")
    elif not actool.is_file() or not current.endswith(f"x86sim {V}"):
        raise m.Fail("toolchain needs updating: pomekit setup --xip XCODE.xip")
    # The compiler, behind ccache (image/Dockerfile has its settings)
    for bin in (HOME / "dev/.local/share/x86sim-dev/toolchains").glob("*/usr/bin"):
        if (bin / "clang").is_symlink():
            real = os.readlink(bin / "clang")
            for name in [p for p in bin.iterdir() if p.is_symlink() and os.readlink(p) == "clang"]:
                name.unlink()
                name.symlink_to(real)
            (bin / "clang").unlink()
            (bin / "clang").write_text(f'#!/bin/sh\nexec /usr/bin/ccache "${{0%/*}}/{real}" "$@"\n')
            (bin / "clang").chmod(0o755)
    install_swiftbuild()
    # Tests run where the phone is, without a toolchain: its frameworks go there ready to load
    if not m.XCTEST.is_dir() or xip:
        r = m.dev("bash", "-euc", """
            from=/root/.swiftpm/swift-sdks/darwin.artifactbundle/Developer/Platforms/iPhoneSimulator.platform/Developer
            to=/out/iPhoneSimulator.platform/Developer; cd "$from"
            P=Library/PrivateFrameworks
            for p in Library/Frameworks $P/XCTestCore.framework $P/XCTestSupport.framework $P/XCTAutomationSupport.framework \\
                usr/lib/lib{XCTestBundleInject,XCTestSwiftSupport,_TestingInterop}.dylib Library/Xcode/Agents/xctest; do
                [ ! -e "$p" ] || { mkdir -p "$to/$(dirname "$p")"; cp -dR "$p" "$to/$p"; }; done
            lipo=$(find /root/.cache/xtool/*.xtoolsdk/toolset/bin -name lipo | head -1)
            find "$to" -type f | while read -r f; do case $(head -c4 "$f" | od -An -tx1 | tr -d ' ') in
                cafebabe | bebafeca) mode=$(stat -c %a "$f"); "$lipo" -thin arm64 "$f" -output "$f.thin"; mv "$f.thin" "$f"; chmod "$mode" "$f" ;; esac; done
            chmod -R a+rX /out""", mounts=[f"{m.wipe_dir(HOME / 'xctest.new')}:/out"], cwd="/root")
        if r.returncode:
            raise m.Fail(f"Apple's test frameworks: {(r.stdout + r.stderr)[-600:]}")
        m.wipe(m.XCTEST)
        (HOME / "xctest.new").rename(m.XCTEST)
    # The SDK is there twice and Apple's asset compiler ten times over: the same bytes, once on disk
    for f in sdk.glob("Developer/Platforms/*/Developer/usr/bin/actool"):
        once(actool, f)
    for copy in (HOME / "dev/.cache/xtool").glob("*.xtoolsdk"):
        for f in copy.rglob("*"):
            once(sdk / f.relative_to(copy), f)
    # What only the installation itself needed. Of its sources' folders, one program is used from where it was built.
    for d in (".cache/pip", ".cache/omarchy-apple-dev", ".npm/_cacache"):
        shutil.rmtree(HOME / "dev" / d, ignore_errors=True)
    cache_actool(actool, built)
    stamp.write_text(identity + "\n")


def once(a, b):
    """The file b becomes another name of a, when they are the same"""
    if a.is_symlink() or b.is_symlink() or not a.is_file() or not b.is_file() or a.samefile(b) or a.stat().st_mode != b.stat().st_mode:
        return
    if filecmp.cmp(a, b, shallow=False):
        tmp = b.with_name(b.name + ".once")
        os.link(a, tmp)
        tmp.rename(b)


def main():
    for d in ("x86sim", "runtimes", "aot", "ocr", "angels", "apps", "builds", "net", "dev"):
        (HOME / d).mkdir(parents=True, exist_ok=True)
    m.prepare_net()
    with m.lock("cache", "waiting for active builds and tests before setup"):
        step("the container images")
        images()
        root(f"chown {OWNER} /x86sim /runtimes /aot /ocr",
             *(f"{HOME}/{d}:/{d}" for d in ("x86sim", "runtimes", "aot", "ocr")))
        try:
            x86sim()
            # Avoid peak scratch use and writeback stalls from unpacking both archives at once.
            runtime()
            bake()
            toolchain(sys.argv[2] if len(sys.argv) > 2 else None)
        finally:
            m.docker("rm", "-f", BOX, check=False)
    step("done")


if __name__ == "__main__":
    try:
        main()
    except m.Fail as e:
        m.say(f"pomekit: {e}")
        sys.exit(1)
