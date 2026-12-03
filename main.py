"""Application entry point with a complete module-import diagnostic.

Run ``python main.py`` to validate every BFL module and launch the CLI.
Run ``python main.py --check-only`` to validate imports without starting the CLI.
"""

from __future__ import annotations

import argparse
import importlib
import sys
import traceback
from pathlib import Path
from types import ModuleType


PROJECT_ROOT = Path(__file__).resolve().parent
PACKAGE_ROOT = PROJECT_ROOT / "bfl"

# Respect the dependency direction documented in README.md.  The order is
# mainly for readable diagnostics; importlib still resolves dependencies.
PACKAGE_ORDER = (
    "core",
    "people",
    "fleet",
    "customers",
    "trips",
    "logs",
    "finance",
    "system",
)


def discover_modules() -> list[str]:
    """Return every importable Python module under the project's bfl package."""
    if not PACKAGE_ROOT.is_dir():
        raise FileNotFoundError(f"BFL package directory not found: {PACKAGE_ROOT}")

    discovered: list[tuple[int, int, str]] = []
    for file_path in PACKAGE_ROOT.rglob("*.py"):
        relative = file_path.relative_to(PROJECT_ROOT).with_suffix("")
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts.pop()
        module_name = ".".join(parts)
        if not module_name:
            continue

        package_name = parts[1] if len(parts) > 1 else ""
        try:
            package_rank = PACKAGE_ORDER.index(package_name)
        except ValueError:
            package_rank = len(PACKAGE_ORDER)

        # Package initializers should be imported before their submodules.
        is_initializer = file_path.name == "__init__.py"
        discovered.append((package_rank, 0 if is_initializer else 1, module_name))

    return [name for _, _, name in sorted(discovered)]


def check_imports() -> tuple[dict[str, ModuleType], list[tuple[str, BaseException, str]]]:
    """Import every BFL module and collect all failures without stopping early."""
    imported: dict[str, ModuleType] = {}
    failures: list[tuple[str, BaseException, str]] = []

    print("\nBFL MODULE IMPORT CHECK")
    print("=" * 72)

    try:
        module_names = discover_modules()
    except Exception as exc:
        print(f"[FAIL] bfl package discovery: {type(exc).__name__}: {exc}")
        return imported, [("bfl (module discovery)", exc, traceback.format_exc())]

    for module_name in module_names:
        try:
            imported[module_name] = importlib.import_module(module_name)
            print(f"[ OK ] {module_name}")
        except Exception as exc:  # Keep checking so every broken module is reported.
            formatted_traceback = traceback.format_exc()
            failures.append((module_name, exc, formatted_traceback))
            print(f"[FAIL] {module_name}: {type(exc).__name__}: {exc}")

    print("-" * 72)
    print(f"Modules checked : {len(module_names)}")
    print(f"Imported OK     : {len(imported)}")
    print(f"Import failures : {len(failures)}")

    if failures:
        print("\nDETAILED IMPORT ERRORS")
        print("=" * 72)
        for module_name, exc, formatted_traceback in failures:
            print(f"\nModule: {module_name}")
            print(f"Error : {type(exc).__name__}: {exc}")
            print("Traceback (shows the file and line that triggered the failure):")
            print(formatted_traceback.rstrip())

    return imported, failures


def launch_system(imported: dict[str, ModuleType]) -> int:
    """Initialize the audit listener, seed demo data, and start the CLI."""
    print("\nSTARTING BFL FLEET & LOGISTICS")
    print("=" * 72)

    try:
        events = imported["bfl.core.events"].events
        AuditLog = imported["bfl.system.audit"].AuditLog
        Company = imported["bfl.system.company"].Company
        load_demo_data = imported["bfl.system.seed"].load_demo_data
        run_cli = imported["bfl.system.cli"].run

        audit = AuditLog()
        audit.attach(events)
        company = Company("BFL")
        load_demo_data(company)
        run_cli(company)
        print("\nBFL system exited normally.")
        return 0
    except Exception as exc:
        # Identify the stage from the deepest BFL frame in the traceback.
        extracted = traceback.extract_tb(exc.__traceback__)
        bfl_frames = [frame for frame in extracted if "/bfl/" in frame.filename.replace("\\", "/")]
        if bfl_frames:
            culprit = bfl_frames[-1]
            relative_file = Path(culprit.filename).resolve().relative_to(PROJECT_ROOT)
            module_name = ".".join(relative_file.with_suffix("").parts)
            if module_name.endswith(".__init__"):
                module_name = module_name.removesuffix(".__init__")
            print(f"\n[ RUNTIME ERROR ] Exception raised in: {module_name}")
            print(f"Location: {relative_file}:{culprit.lineno} in {culprit.name}()")
            callers = []
            for frame in bfl_frames[:-1]:
                frame_path = Path(frame.filename).resolve().relative_to(PROJECT_ROOT)
                caller_module = ".".join(frame_path.with_suffix("").parts)
                if caller_module.endswith(".__init__"):
                    caller_module = caller_module.removesuffix(".__init__")
                callers.append(f"{caller_module}:{frame.lineno}")
            if callers:
                print("BFL call path: " + " -> ".join(callers + [f"{module_name}:{culprit.lineno}"]))
        else:
            print("\n[ RUNTIME ERROR ] Failure occurred in main.py or external code.")

        print(f"Error: {type(exc).__name__}: {exc}")
        print("Full traceback:")
        traceback.print_exc()
        return 1


def main() -> int:
    """Check project imports, then run the system unless check-only was used."""
    parser = argparse.ArgumentParser(description="BFL Fleet & Logistics launcher")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="check every BFL module import without launching the interactive CLI",
    )
    args = parser.parse_args()

    # Ensure imports work when this file is launched from another directory.
    project_path = str(PROJECT_ROOT)
    if project_path not in sys.path:
        sys.path.insert(0, project_path)

    imported, failures = check_imports()
    if failures:
        print("\nSystem startup cancelled because one or more module imports failed.")
        print("Fix the modules listed above, then run: python main.py")
        return 1

    if args.check_only:
        print("\nAll BFL modules imported successfully. Check-only mode complete.")
        return 0

    return launch_system(imported)


if __name__ == "__main__":
    raise SystemExit(main())
