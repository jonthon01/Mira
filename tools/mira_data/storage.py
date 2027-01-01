"""A local storage boundary, not a grant of market-data entitlement."""
from pathlib import Path
from .net import FetchError

REPO_ROOT=Path(__file__).resolve().parents[2]

class StoragePolicyError(FetchError):
    pass

def ensure_private_out_dir(out_dir: str) -> None:
    try:
        repo_root=REPO_ROOT.resolve()
        private_root=repo_root/"private"
        if private_root.is_symlink() or private_root.resolve() != private_root:
            raise StoragePolicyError("storage_scope_blocked: private root must not be linked")
        target=Path(out_dir).resolve()
    except StoragePolicyError:
        raise
    except (OSError,RuntimeError) as exc:
        raise StoragePolicyError("storage_scope_blocked: invalid private path") from exc
    if not target.is_relative_to(private_root):
        raise StoragePolicyError("storage_scope_blocked: restricted data may only be written beneath this checkout's private directory; use --no-emit or an authorized private destination")


def safe_filename(name: str) -> str:
    if (not isinstance(name,str) or not name or name in (".","..")
            or "/" in name or "\\" in name or "\x00" in name or ":" in name):
        raise StoragePolicyError("storage_scope_blocked: invalid artifact filename")
    return name


def ensure_private_output_files(out_dir: str, names: list[str]) -> None:
    ensure_private_out_dir(out_dir)
    for name in names:
        path=Path(out_dir)/safe_filename(name)
        try:
            if path.is_symlink() or (path.exists() and path.stat().st_nlink>1):
                raise StoragePolicyError("storage_scope_blocked: linked private output file")
            ensure_private_out_dir(path.resolve().parent)
        except (OSError,RuntimeError) as exc:
            raise StoragePolicyError("storage_scope_blocked: invalid private output file") from exc
