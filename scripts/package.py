"""Create a source-only archive with executable Bash modes and no local state."""

from pathlib import Path
import zipfile, subprocess, json, re
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
candidates = (
    subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
    )
    .decode()
    .split("\0")
)
secrets = [
    v.encode()
    for name, v in dotenv_values(root / ".env").items()
    if v
    and any(word in name for word in ["PASSWORD", "SECRET", "KEY", "DATABASE_URL"])
    and len(v) > 10
]
paths = []
for name in sorted(set(candidates)):
    if not name:
        continue
    path = root / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 5_000_000:
        raise ValueError("Review file " + name)
    if any(
        part
        in (
            ".git",
            ".env",
            ".local",
            "uploads",
            "node_modules",
            "dist",
            ".venv",
            "__pycache__",
            "coverage",
        )
        for part in path.parts
    ):
        raise ValueError("Private file " + name)
    content = path.read_bytes()
    if any(secret in content for secret in secrets):
        raise ValueError("Secret found in " + name)
    if name.endswith(".json"):
        json.loads(content)
    if name.endswith(".md"):
        for link in re.findall(r"\]\(([^\s)]+)\)", content.decode("utf8")):
            if (
                not link.startswith(("http", "#"))
                and not (path.parent / link.split("#")[0]).exists()
            ):
                raise ValueError("Broken link in " + name + " " + link)
    paths.append(path)
target = root / "DataSentinel-source.zip"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in paths:
        info = zipfile.ZipInfo.from_file(
            path, "DataSentinel/" + path.relative_to(root).as_posix()
        )
        info.create_system = 3
        info.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
        archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    print(f"Verified {len(paths)} files in {target.name}")
