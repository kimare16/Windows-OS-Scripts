import argparse
import csv
import fnmatch
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


DEFAULT_TARGET_PATH = Path(os.environ.get("LOCALAPPDATA", "")) / "Temp"

APP_HINTS = {
    "firefox": "Mozilla Firefox",
    "crashhelper": "Mozilla Firefox crash helper",
    "chrome": "Google Chrome",
    "msedge": "Microsoft Edge",
    "brave": "Brave Browser",
    "opera": "Opera Browser",
    "code": "Visual Studio Code",
    "node": "Node.js / VS Code extension",
    "python": "Python",
    "python3": "Python",
    "pyright": "Pyright / VS Code Python tooling",
    "powershell": "PowerShell",
    "pwsh": "PowerShell",
    "explorer": "Windows Explorer",
    "teams": "Microsoft Teams",
    "onedrive": "Microsoft OneDrive",
    "discord": "Discord",
    "steam": "Steam",
    "epicgameslauncher": "Epic Games Launcher",
    "avast": "Avast",
    "avg": "AVG",
    "setup": "Installer / Setup process",
    "msiexec": "Windows Installer",
    "runtimebroker": "Windows Runtime Broker",
    "searchindexer": "Windows Search Indexer",
    "acrobat": "Adobe Acrobat / Reader",
    "acrord32": "Adobe Acrobat Reader",
    "adobearm": "Adobe Acrobat Update Service",
    "adobe": "Adobe application",
}

PATH_HINTS = {
    "vscode": "Visual Studio Code",
    "pyright": "Pyright / VS Code Python tooling",
    "python-languageserver": "Python language server",
    "wpf": "WPF/.NET application",
    "collab": "Collaboration component / browser or WebView app",
    "fxsapi": "Fax service / Windows component or legacy app",
    "firefox": "Mozilla Firefox",
    "mozilla": "Mozilla Firefox",
    "chrome": "Google Chrome",
    "edge": "Microsoft Edge",
    "msedge": "Microsoft Edge",
    "avast": "Avast",
    "avg": "AVG",
    "acrobat": "Adobe Acrobat / Reader",
    "acrord32": "Adobe Acrobat Reader",
    "adobearm": "Adobe Acrobat Update Service",
    "adobe": "Adobe application",
}


def header(title: str) -> None:
    print()
    print("=" * 100)
    print(title)
    print("=" * 100)


def is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def is_command_available(command: str) -> bool:
    return shutil.which(command) is not None


def run_command(cmd: list[str], timeout: int = 45) -> str:
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return ((completed.stdout or "") + (completed.stderr or "")).strip()
    except FileNotFoundError:
        return ""
    except subprocess.TimeoutExpired:
        return "[TIMEOUT]"
    except Exception as error:
        return f"[ERROR] {error}"


def try_install_sysinternals_with_chocolatey() -> bool:
    if not is_command_available("choco"):
        print("Chocolatey not found. Cannot auto-install Sysinternals.")
        return False

    if not is_admin():
        print("Chocolatey found, but script is not running as Administrator.")
        print("Run PowerShell or Windows Terminal as Administrator and try again.")
        return False

    print()
    print("Sysinternals Handle not found.")
    print("Attempting to install Sysinternals using Chocolatey...")
    print("Command: choco install sysinternals -y")
    print()

    output = run_command(
        ["choco", "install", "sysinternals", "-y"],
        timeout=300,
    )

    print(output)
    return True


def find_handle_exe(auto_install: bool = False) -> str | None:
    script_dir = Path(__file__).resolve().parent
    current_dir = Path.cwd().resolve()

    local_candidates = [
        current_dir / "BIN" / "handle64.exe",
        current_dir / "BIN" / "handle.exe",
        script_dir / "BIN" / "handle64.exe",
        script_dir / "BIN" / "handle.exe",
        current_dir / "handle64.exe",
        current_dir / "handle.exe",
        script_dir / "handle64.exe",
        script_dir / "handle.exe",
    ]

    for candidate in local_candidates:
        if candidate.exists():
            return str(candidate)

    found = shutil.which("handle64.exe") or shutil.which("handle.exe")
    if found:
        return found

    if auto_install:
        try_install_sysinternals_with_chocolatey()

        found = shutil.which("handle64.exe") or shutil.which("handle.exe")
        if found:
            return found

        common_candidates = [
            Path("C:/ProgramData/chocolatey/bin/handle64.exe"),
            Path("C:/ProgramData/chocolatey/bin/handle.exe"),
            Path("C:/ProgramData/chocolatey/lib/sysinternals/tools/handle64.exe"),
            Path("C:/ProgramData/chocolatey/lib/sysinternals/tools/handle.exe"),
            Path("C:/ProgramData/chocolatey/lib/sysinternals/tools/SysinternalsSuite/handle64.exe"),
            Path("C:/ProgramData/chocolatey/lib/sysinternals/tools/SysinternalsSuite/handle.exe"),
        ]

        for candidate in common_candidates:
            if candidate.exists():
                return str(candidate)

    return None


def guess_probable_app_from_process(process_name: str, command_line: str = "") -> str:
    haystack = f"{process_name} {command_line}".lower()

    for key, app in APP_HINTS.items():
        if key in haystack:
            return app

    if process_name:
        return f"Unknown / check process: {process_name}"

    return "Unknown"


def guess_probable_app_from_path(path: Path) -> str:
    name = path.name.lower()
    full = str(path).lower()

    for key, app in PATH_HINTS.items():
        if key in name or key in full:
            return app

    return "Unknown"


def can_open_file_exclusive(path: Path) -> tuple[bool, str]:
    try:
        with open(path, "r+b"):
            pass
        return True, ""
    except PermissionError as error:
        return False, f"PermissionError: {error}"
    except OSError as error:
        return False, f"OSError: {error}"


def can_write_inside_folder(path: Path) -> tuple[bool, str]:
    test_file = path / f"__lock_test_{os.getpid()}.tmp"

    try:
        with open(test_file, "w", encoding="utf-8") as file_handle:
            file_handle.write("test")
        test_file.unlink()
        return True, ""
    except PermissionError as error:
        return False, f"PermissionError: {error}"
    except OSError as error:
        return False, f"OSError: {error}"


def get_folder_size(path: Path) -> str:
    total_size = 0

    try:
        for root, _, files in os.walk(path):
            for name in files:
                file_path = Path(root) / name
                try:
                    total_size += file_path.stat().st_size
                except Exception:
                    pass
        return f"{total_size} bytes"
    except Exception:
        return "unknown"


def inspect_path(path: Path) -> dict:
    result = {
        "Name": path.name,
        "Path": str(path),
        "Exists": path.exists(),
        "Type": "missing",
        "Size": "",
        "LastModified": "",
        "LockedOrDenied": False,
        "Reason": "",
        "Processes": "",
        "Pids": "",
        "Handles": "",
        "HandleTypes": "",
        "HandlePaths": "",
        "ProcessPaths": "",
        "CommandLines": "",
        "ProbableApp": guess_probable_app_from_path(path),
        "DetectionMethod": "path-hint",
    }

    if not path.exists():
        return result

    try:
        stat = path.stat()
        result["LastModified"] = datetime.fromtimestamp(stat.st_mtime).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    except Exception:
        result["LastModified"] = "unknown"

    if path.is_dir():
        result["Type"] = "folder"
        ok, reason = can_write_inside_folder(path)
        result["LockedOrDenied"] = not ok
        result["Reason"] = reason
        result["Size"] = get_folder_size(path)
    else:
        result["Type"] = "file"
        ok, reason = can_open_file_exclusive(path)
        result["LockedOrDenied"] = not ok
        result["Reason"] = reason

        try:
            result["Size"] = f"{path.stat().st_size} bytes"
        except Exception:
            result["Size"] = "unknown"

    return result


def parse_handle_output(output: str) -> list[dict]:
    results = []
    current_process = ""
    current_pid = ""

    for line in output.splitlines():
        clean = line.strip()

        if not clean:
            continue

        lower_clean = clean.lower()

        if ".exe" in lower_clean and "pid:" in lower_clean:
            exe_index = lower_clean.find(".exe") + 4
            current_process = clean[:exe_index].strip()

            after_process = clean[exe_index:].strip()
            after_process_parts = after_process.split()
            current_pid = ""

            for index, part in enumerate(after_process_parts):
                if part.lower() == "pid:" and index + 1 < len(after_process_parts):
                    current_pid = after_process_parts[index + 1]
                    break

            if "type:" in lower_clean:
                parsed = parse_single_line_handle(clean, current_process, current_pid)
                if parsed:
                    results.append(parsed)
                    continue

        if current_process and ("file" in lower_clean or "directory" in lower_clean):
            parsed = parse_followup_handle_line(clean, current_process, current_pid)
            if parsed:
                results.append(parsed)

    return results


def parse_single_line_handle(line: str, process_name: str, pid: str) -> dict | None:
    parts = line.split()

    try:
        type_index = next(
            index for index, part in enumerate(parts) if part.lower() == "type:"
        )
    except StopIteration:
        return None

    if type_index + 2 >= len(parts):
        return None

    handle_type = parts[type_index + 1]
    handle_token = parts[type_index + 2]

    if not handle_token.endswith(":"):
        return None

    handle_id = handle_token.rstrip(":")
    handle_token_index = line.find(handle_token)

    if handle_token_index == -1:
        return None

    handle_path = line[handle_token_index + len(handle_token):].strip()

    if not handle_path:
        return None

    return {
        "Process": process_name,
        "Pid": pid,
        "Handle": handle_id,
        "HandleType": handle_type,
        "HandlePath": handle_path,
        "Raw": line,
        "ProbableApp": guess_probable_app_from_process(process_name, handle_path),
    }


def parse_followup_handle_line(line: str, process_name: str, pid: str) -> dict | None:
    parts = line.split()

    if len(parts) < 3:
        return None

    handle_token = parts[0]

    if not handle_token.endswith(":"):
        return None

    handle_id = handle_token.rstrip(":")
    handle_type = parts[1]

    marker = f"{handle_token} {handle_type}"
    marker_index = line.find(marker)

    if marker_index == -1:
        return None

    handle_path = line[marker_index + len(marker):].strip()

    if ")" in handle_path:
        handle_path = handle_path.split(")", 1)[1].strip()

    if not handle_path:
        return None

    return {
        "Process": process_name,
        "Pid": pid,
        "Handle": handle_id,
        "HandleType": handle_type,
        "HandlePath": handle_path,
        "Raw": line,
        "ProbableApp": guess_probable_app_from_process(process_name, handle_path),
    }


def get_handle_locks_for_path(path: Path, handle_cmd: str | None) -> list[dict]:
    if not handle_cmd or not path.exists():
        return []

    output = run_command([handle_cmd, "-accepteula", str(path)], timeout=15)

    if not output or output == "[TIMEOUT]" or "No matching handles found" in output:
        return []

    return parse_handle_output(output)


def get_processes_commandlines_referencing(target_path: Path) -> list[dict]:
    ps_script = """
$procs = Get-CimInstance Win32_Process | Select-Object ProcessId, Name, ExecutablePath, CommandLine
$procs | ConvertTo-Json -Depth 3
"""

    output = run_command(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps_script,
        ],
        timeout=30,
    )

    if not output:
        return []

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return []

    if isinstance(data, dict):
        data = [data]

    target_full = str(target_path).lower()
    target_name = target_path.name.lower()
    matches = []

    for proc in data:
        name = proc.get("Name") or ""
        pid = str(proc.get("ProcessId") or "")
        executable_path = proc.get("ExecutablePath") or ""
        command_line = proc.get("CommandLine") or ""
        cmd_lower = command_line.lower()

        if target_full in cmd_lower or target_name in cmd_lower:
            matches.append(
                {
                    "Process": name,
                    "Pid": pid,
                    "ProcessPath": executable_path,
                    "CommandLine": command_line,
                    "ProbableApp": guess_probable_app_from_process(name, command_line),
                }
            )

    return matches


def get_process_metadata_by_pid(pids: set[str]) -> dict[str, dict]:
    clean_pids = sorted(pid for pid in pids if pid and pid.isdigit())

    if not clean_pids:
        return {}

    pid_filter = ",".join(clean_pids)

    ps_script = f"""
$pids = @({pid_filter})
Get-CimInstance Win32_Process | Where-Object {{ $pids -contains $_.ProcessId }} | Select-Object ProcessId, Name, ExecutablePath, CommandLine | ConvertTo-Json -Depth 3
"""

    output = run_command(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps_script,
        ],
        timeout=30,
    )

    if not output:
        return {}

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return {}

    if isinstance(data, dict):
        data = [data]

    metadata = {}

    for proc in data:
        pid = str(proc.get("ProcessId") or "")
        metadata[pid] = {
            "Process": proc.get("Name") or "",
            "Pid": pid,
            "ProcessPath": proc.get("ExecutablePath") or "",
            "CommandLine": proc.get("CommandLine") or "",
        }

    return metadata


def normalize_path_string(path_value: str) -> str:
    return path_value.strip().replace("/", "\\").lower()


def handle_match_belongs_to_item(match: dict, item_path: Path, item_type: str) -> bool:
    handle_path = normalize_path_string(match.get("HandlePath", ""))
    target_path = normalize_path_string(str(item_path))

    if not handle_path or not target_path:
        return False

    if item_type == "folder":
        return handle_path == target_path or handle_path.startswith(target_path + "\\")

    return handle_path == target_path


def merge_handle_matches(
    item: dict,
    handle_matches: list[dict],
    process_metadata: dict[str, dict],
) -> dict:
    processes = sorted(set(match["Process"] for match in handle_matches if match.get("Process")))
    pids = sorted(set(match["Pid"] for match in handle_matches if match.get("Pid")))
    handles = sorted(set(match["Handle"] for match in handle_matches if match.get("Handle")))
    handle_types = sorted(set(match["HandleType"] for match in handle_matches if match.get("HandleType")))
    handle_paths = sorted(set(match["HandlePath"] for match in handle_matches if match.get("HandlePath")))
    apps = sorted(set(match["ProbableApp"] for match in handle_matches if match.get("ProbableApp")))

    process_paths = []
    command_lines = []

    for pid in pids:
        metadata = process_metadata.get(pid, {})
        if metadata.get("ProcessPath"):
            process_paths.append(metadata["ProcessPath"])
        if metadata.get("CommandLine"):
            command_lines.append(metadata["CommandLine"])

    item["Processes"] = ", ".join(processes)
    item["Pids"] = ", ".join(pids)
    item["Handles"] = ", ".join(handles)
    item["HandleTypes"] = ", ".join(handle_types)
    item["HandlePaths"] = " | ".join(handle_paths)
    item["ProcessPaths"] = " | ".join(sorted(set(process_paths)))
    item["CommandLines"] = " | ".join(sorted(set(command_lines)))
    item["ProbableApp"] = ", ".join(apps) if apps else item["ProbableApp"]
    item["DetectionMethod"] = "handle.exe"

    return item


def enrich_with_process_info(
    items: list[dict],
    handle_cmd: str | None,
    global_handle_matches: list[dict],
    process_metadata: dict[str, dict],
) -> list[dict]:
    for item in items:
        path = Path(item["Path"])

        item_handle_matches = [
            match
            for match in global_handle_matches
            if handle_match_belongs_to_item(match, path, item["Type"])
        ]

        if not item_handle_matches:
            item_handle_matches = get_handle_locks_for_path(path, handle_cmd)

        if item_handle_matches:
            merge_handle_matches(item, item_handle_matches, process_metadata)
            continue

        commandline_matches = get_processes_commandlines_referencing(path)

        if commandline_matches:
            processes = sorted(set(match["Process"] for match in commandline_matches if match.get("Process")))
            pids = sorted(set(match["Pid"] for match in commandline_matches if match.get("Pid")))
            process_paths = sorted(set(match["ProcessPath"] for match in commandline_matches if match.get("ProcessPath")))
            command_lines = sorted(set(match["CommandLine"] for match in commandline_matches if match.get("CommandLine")))
            apps = sorted(set(match["ProbableApp"] for match in commandline_matches if match.get("ProbableApp")))

            item["Processes"] = ", ".join(processes)
            item["Pids"] = ", ".join(pids)
            item["ProcessPaths"] = " | ".join(process_paths)
            item["CommandLines"] = " | ".join(command_lines)
            item["ProbableApp"] = ", ".join(apps) if apps else item["ProbableApp"]
            item["DetectionMethod"] = "command-line-reference"

    return items


def print_report(items: list[dict]) -> None:
    header("Directory Lock Report")

    columns = [
        ("Status", 16),
        ("Type", 8),
        ("Name", 42),
        ("Size", 14),
        ("ProbableApp", 34),
        ("Processes", 28),
        ("PID", 10),
        ("Handle", 10),
        ("Method", 18),
    ]

    print("".join(title.ljust(width) for title, width in columns))
    print("-" * 180)

    for item in items:
        status = "BLOCKED/DENIED" if item["LockedOrDenied"] else "OK"

        row = {
            "Status": status,
            "Type": item["Type"],
            "Name": item["Name"][:40],
            "Size": item["Size"][:12],
            "ProbableApp": item["ProbableApp"][:32],
            "Processes": item["Processes"][:26],
            "PID": item["Pids"][:8],
            "Handle": item["Handles"][:8],
            "Method": item["DetectionMethod"][:16],
        }

        print(
            row["Status"].ljust(16)
            + row["Type"].ljust(8)
            + row["Name"].ljust(42)
            + row["Size"].ljust(14)
            + row["ProbableApp"].ljust(34)
            + row["Processes"].ljust(28)
            + row["PID"].ljust(10)
            + row["Handle"].ljust(10)
            + row["Method"].ljust(18)
        )

    locked = [item for item in items if item["LockedOrDenied"]]

    if locked:
        header("Blocked / Denied Details")

        for item in locked:
            print(f"Name:          {item['Name']}")
            print(f"Path:          {item['Path']}")
            print(f"Type:          {item['Type']}")
            print(f"Size:          {item['Size']}")
            print(f"LastModified:  {item['LastModified']}")
            print(f"Reason:        {item['Reason']}")
            print(f"Processes:     {item['Processes'] or 'Not identified'}")
            print(f"PIDs:          {item['Pids'] or 'N/A'}")
            print(f"Handles:       {item['Handles'] or 'N/A'}")
            print(f"HandleTypes:   {item['HandleTypes'] or 'N/A'}")
            print(f"HandlePaths:   {item['HandlePaths'] or 'N/A'}")
            print(f"ProcessPaths:  {item['ProcessPaths'] or 'N/A'}")
            print(f"CommandLines:  {item['CommandLines'] or 'N/A'}")
            print(f"ProbableApp:   {item['ProbableApp']}")
            print(f"Method:        {item['DetectionMethod']}")
            print()


def print_summary(items: list[dict], total_before_filter: int) -> None:
    blocked_items = [item for item in items if item["LockedOrDenied"]]
    process_items = [item for item in items if item["Processes"]]
    method_counter = Counter(item["DetectionMethod"] for item in items)
    app_counter = Counter(item["ProbableApp"] for item in process_items if item["ProbableApp"])

    header("Summary")
    print(f"Scanned items:        {total_before_filter}")
    print(f"Report items:         {len(items)}")
    print(f"Blocked/Denied:       {len(blocked_items)}")
    print(f"Processes identified: {len(process_items)}")

    if method_counter:
        print()
        print("Detection methods:")
        for method, count in method_counter.most_common():
            print(f"- {method}: {count}")

    if app_counter:
        print()
        print("Top probable apps:")
        for app, count in app_counter.most_common(10):
            print(f"- {app}: {count}")


def export_csv(items: list[dict], output_path: Path) -> None:
    fieldnames = get_export_fieldnames()

    with output_path.open("w", newline="", encoding="utf-8-sig") as file_handle:
        writer = csv.DictWriter(file_handle, fieldnames=fieldnames)
        writer.writeheader()

        for item in items:
            writer.writerow({key: item.get(key, "") for key in fieldnames})


def export_json(items: list[dict], output_path: Path) -> None:
    with output_path.open("w", encoding="utf-8") as file_handle:
        json.dump(items, file_handle, indent=2, ensure_ascii=False)


def get_export_fieldnames() -> list[str]:
    return [
        "Name",
        "Path",
        "Exists",
        "Type",
        "Size",
        "LastModified",
        "LockedOrDenied",
        "Reason",
        "Processes",
        "Pids",
        "Handles",
        "HandleTypes",
        "HandlePaths",
        "ProcessPaths",
        "CommandLines",
        "ProbableApp",
        "DetectionMethod",
    ]


def get_directory_items(
    target_path: Path,
    recursive: bool,
    max_depth: int | None,
) -> list[Path]:
    if not recursive:
        return [path for path in target_path.iterdir()]

    items = []

    for path in target_path.rglob("*"):
        if max_depth is not None:
            relative_depth = len(path.relative_to(target_path).parts)
            if relative_depth > max_depth:
                continue
        items.append(path)

    return items


def item_matches_filters(
    path: Path,
    include_patterns: list[str],
    exclude_patterns: list[str],
) -> bool:
    name = path.name
    full_path = str(path)

    if include_patterns:
        included = any(
            fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(full_path, pattern)
            for pattern in include_patterns
        )
        if not included:
            return False

    if exclude_patterns:
        excluded = any(
            fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(full_path, pattern)
            for pattern in exclude_patterns
        )
        if excluded:
            return False

    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit a Windows directory for locked or access-denied files."
    )

    parser.add_argument(
        "directory",
        nargs="?",
        default=str(DEFAULT_TARGET_PATH),
        help="Directory to audit. Defaults to the current user's Temp folder.",
    )

    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Scan recursively.",
    )

    parser.add_argument(
        "--max-depth",
        type=int,
        default=None,
        help="Maximum recursion depth when using --recursive.",
    )

    parser.add_argument(
        "--include",
        action="append",
        default=[],
        help="Include only items matching this pattern. Can be used multiple times.",
    )

    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude items matching this pattern. Can be used multiple times.",
    )

    parser.add_argument(
        "--csv",
        default="",
        help="Optional CSV output path.",
    )

    parser.add_argument(
        "--json",
        default="",
        help="Optional JSON output path.",
    )

    parser.add_argument(
        "--only-blocked",
        action="store_true",
        help="Only print blocked or access-denied items.",
    )

    parser.add_argument(
        "--auto-install",
        action="store_true",
        help="Try to install Sysinternals with Chocolatey if Handle is missing.",
    )

    return parser.parse_args()


def main() -> None:
    if os.name != "nt":
        print("This script is intended for Windows.")
        sys.exit(1)

    args = parse_args()
    target_path = Path(args.directory).expanduser().resolve()

    header("Windows Directory Lock Audit")

    print(f"Running as admin: {is_admin()}")
    print(f"Target path:      {target_path}")
    print(f"Recursive:        {args.recursive}")
    print(f"Max depth:        {args.max_depth if args.max_depth is not None else 'unlimited'}")
    print(f"Include filters:  {args.include if args.include else 'none'}")
    print(f"Exclude filters:  {args.exclude if args.exclude else 'none'}")
    print(f"Auto-install:     {args.auto_install}")

    if not target_path.exists():
        print()
        print(f"[ERROR] Directory does not exist: {target_path}")
        sys.exit(1)

    if not target_path.is_dir():
        print()
        print(f"[ERROR] Target is not a directory: {target_path}")
        sys.exit(1)

    handle_cmd = find_handle_exe(auto_install=args.auto_install)

    if handle_cmd:
        print(f"Handle.exe:       {handle_cmd}")
    else:
        print("Handle.exe:       not found")
        print("Note: exact process detection is better with Sysinternals Handle.")

    header("Scanning items")

    try:
        paths = get_directory_items(target_path, args.recursive, args.max_depth)
        paths = [
            path
            for path in paths
            if item_matches_filters(path, args.include, args.exclude)
        ]
    except Exception as error:
        print(f"[ERROR] Could not list directory: {error}")
        sys.exit(1)

    items = [inspect_path(path) for path in sorted(paths, key=lambda item: str(item).lower())]

    blocked_items = [item for item in items if item["LockedOrDenied"]]
    non_blocked_items = [item for item in items if not item["LockedOrDenied"]]

    print(f"Items found:      {len(items)}")
    print(f"Blocked/Denied:   {len(blocked_items)}")

    global_handle_matches = []
    process_metadata = {}

    blocked_items = enrich_with_process_info(
        blocked_items,
        handle_cmd,
        global_handle_matches,
        process_metadata,
    )

    final_items = blocked_items + non_blocked_items
    final_items = sorted(
        final_items,
        key=lambda item: (not item["LockedOrDenied"], item["Name"].lower()),
    )

    total_before_filter = len(final_items)

    if args.only_blocked:
        final_items = [item for item in final_items if item["LockedOrDenied"]]

    print_report(final_items)
    print_summary(final_items, total_before_filter)

    if args.csv:
        csv_path = Path(args.csv).expanduser().resolve()
        export_csv(final_items, csv_path)
        print(f"CSV report exported to: {csv_path}")

    if args.json:
        json_path = Path(args.json).expanduser().resolve()
        export_json(final_items, json_path)
        print(f"JSON report exported to: {json_path}")

    header("Done")

    if not handle_cmd:
        print("For best results, place handle64.exe inside BIN and run as Administrator.")


if __name__ == "__main__":
    main()
