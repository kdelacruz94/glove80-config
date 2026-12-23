#!/usr/bin/env python3
"""Replace the manually staged Layer Viz copies with links to a checkout."""
import argparse
import os
from pathlib import Path

from check_layout_json import usable_export

LAYOUT = "V52-Everforest-QWERTY.json"
BACKUP_SUFFIX = ".before-viz-link"


def present(path):
    return path.exists() or path.is_symlink()


def backup(path):
    return path.with_name(path.name + BACKUP_SUFFIX)


def location(path):
    # Resolve data directory aliases without following the managed layout link.
    return path.parent.resolve() / path.name


def read_target(path):
    target = path.readlink()
    if os.name == "nt":
        raw = str(target)
        if raw.startswith("\\\\?\\UNC\\"):
            return Path("\\\\" + raw[8:])
        if raw.startswith("\\\\?\\"):
            return Path(raw[4:])
    return target


def managed(installed, viz):
    if not (installed.is_symlink() and viz.is_symlink()):
        return False
    target = read_target(viz)
    return (target.is_absolute() and target.name == LAYOUT
            and location(target.parent) == location(installed))


def retarget(path, target):
    if os.name == "nt":
        # Windows cannot overwrite a directory symlink via os.replace.
        staged = path.with_name(path.name + ".viz-link-tmp")
        path.rename(staged)
        try:
            path.symlink_to(target, target_is_directory=True)
        except OSError:
            staged.rename(path)
            raise
        staged.unlink()
        return
    # Replace the directory link atomically, including on repeat installs.
    temporary = path.with_name(path.name + ".viz-link-tmp")
    temporary.symlink_to(target, target_is_directory=True)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def install(source, installed, viz):
    if not (source / LAYOUT).is_file():
        raise ValueError(f"missing layout: {source / LAYOUT}")
    destination = location(installed)
    if source == destination or destination in source.parents:
        raise ValueError("source must be outside the installed layout directory")
    # Refuse a file the visualizer would silently replace with stale labels.
    if problems := usable_export(source / LAYOUT):
        raise ValueError(f"{source / LAYOUT}: {'; '.join(problems)}")
    if managed(installed, viz):
        retarget(installed, source)
        return

    # Refuse backup collisions before touching either original.
    for path in (installed, viz):
        if present(backup(path)):
            raise ValueError(f"backup already exists: {backup(path)}")
    moved, linked = [], []
    try:
        for path, target in ((installed, source), (viz, installed / LAYOUT)):
            path.parent.mkdir(parents=True, exist_ok=True)
            if present(path):
                path.rename(backup(path))
                moved.append(path)
            path.symlink_to(target, target_is_directory=(path == installed))
            linked.append(path)
    except OSError:
        for path in reversed(linked):
            path.unlink()
        for path in reversed(moved):
            backup(path).rename(path)
        raise


def rollback(installed, viz):
    if not managed(installed, viz):
        raise ValueError("expected managed links at both paths; refusing rollback")
    # A removed preview may dangle. An existing target must still be a layout.
    if installed.exists() and not (installed / LAYOUT).is_file():
        raise ValueError("installed link no longer points to a layout; refusing rollback")
    for path in (viz, installed):
        path.unlink()
        if present(backup(path)):
            backup(path).rename(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--source", type=Path,
                        default=Path(__file__).resolve().parents[1],
                        help="checkout/worktree root (default: this script's repo)")
    action.add_argument("--rollback", action="store_true",
                        help="restore the copies saved by the first install")
    args = parser.parse_args()
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
    if not data.is_absolute():
        parser.error("XDG_DATA_HOME must be absolute")
    installed = data / "glove80-config/layout"
    viz = home / "Downloads/MoergoLayerViz Layout" / LAYOUT
    try:
        if args.rollback:
            rollback(installed, viz)
            print("Restored the original Layer Viz layout copies.")
        else:
            source = (args.source.expanduser() / "layout").resolve()
            install(source, installed, viz)
            print(f"{viz} -> {installed / LAYOUT} -> {source / LAYOUT}")
            print("Select this Downloads file in Layer Viz, then Refresh after updates.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
