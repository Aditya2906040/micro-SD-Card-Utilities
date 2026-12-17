import ctypes
import json
import msvcrt
import os
import subprocess
import sys
from ctypes import wintypes


# ============================================================
# ESC-CANCELLABLE INPUT
# ============================================================

class ExitRequested(Exception):
    """Raised when the user presses Esc at an input prompt."""


def input_with_esc(prompt):
    print(prompt, end="", flush=True)
    entered_text = ""

    while True:
        char = msvcrt.getwch()

        if char == "\x1b":
            print("\n\nESC pressed. Exiting program...")
            raise ExitRequested

        if char in ("\r", "\n"):
            print()
            return entered_text

        if char == "\b":
            if entered_text:
                entered_text = entered_text[:-1]
                print("\b \b", end="", flush=True)
            continue

        # Consume special keys (arrows, function keys, etc.).
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue

        entered_text += char
        print(char, end="", flush=True)


# ============================================================
# GET READ PARAMETERS
# ============================================================

def get_read_parameters(last_lba, logical_sector_size):
    print("\n" + "=" * 55)
    print("                 READ CONFIGURATION")
    print("=" * 55)
    print(f"Card Last LBA       : {last_lba}")
    print(f"Logical Sector Size : {logical_sector_size} bytes")

    # Sector size
    while True:
        sector_input = input_with_esc(
            f"\nEnter sector size [{logical_sector_size}]: "
        ).strip()

        if not sector_input:
            sector_size = logical_sector_size
            break

        try:
            sector_size = int(sector_input)
        except ValueError:
            print("ERROR: Please enter a valid integer.")
            continue

        if sector_size <= 0:
            print("ERROR: Sector size must be greater than zero.")
            continue

        if sector_size != logical_sector_size:
            print(
                f"ERROR: This device uses a logical sector size "
                f"of {logical_sector_size} bytes."
            )
            continue

        break

    # Starting LBA
    while True:
        try:
            start_lba = int(input_with_esc("\nEnter starting LBA: ").strip())
        except ValueError:
            print("ERROR: Please enter a valid integer.")
            continue

        if start_lba < 0:
            print("ERROR: LBA cannot be negative.")
            continue

        if start_lba > last_lba:
            print(f"ERROR: Starting LBA cannot exceed {last_lba}.")
            continue

        break

    # Number of sectors
    while True:
        try:
            sector_count = int(
                input_with_esc("\nEnter number of sectors: ").strip()
            )
        except ValueError:
            print("ERROR: Please enter a valid integer.")
            continue

        if sector_count <= 0:
            print("ERROR: Number of sectors must be greater than zero.")
            continue

        end_lba = start_lba + sector_count - 1

        if end_lba > last_lba:
            max_sectors = last_lba - start_lba + 1
            print("\nERROR: Requested read exceeds card capacity.")
            print(f"Starting LBA       : {start_lba}")
            print(f"Requested sectors  : {sector_count}")
            print(f"Maximum sectors    : {max_sectors}")
            print(f"Card Last LBA      : {last_lba}")
            print(f"Calculated End LBA : {end_lba}")
            continue

        break

    print(f"\nRead range: LBA {start_lba} to {end_lba}")

    # Output file
    while True:
        output_file = input_with_esc(
            "\nEnter output filename (Press Enter for terminal): "
        ).strip()

        if not output_file:
            break

        if os.path.isdir(output_file):
            print("ERROR: The specified path is a directory.")
            continue

        if not os.path.exists(output_file):
            break

        overwrite = input_with_esc(
            f"File '{output_file}' already exists. Overwrite? (Y/n): "
        ).strip().lower()

        if overwrite in ("", "y", "yes"):
            break
        if overwrite in ("n", "no"):
            print("Please enter another filename.")
        else:
            print("Please enter y or n.")

    return start_lba, sector_count, sector_size, output_file


# ============================================================
# DRIVE ENUMERATION
# ============================================================

def get_available_drives():
    command = r"""
    $disks = @(Get-Disk | Where-Object {$_.BusType -eq 'USB'})

    $result = foreach ($disk in $disks) {
        $parts = Get-Partition -DiskNumber $disk.Number `
            -ErrorAction SilentlyContinue
        $volumes = $parts | Get-Volume -ErrorAction SilentlyContinue

        $labels = @(
            $volumes |
            Where-Object {$_.FileSystemLabel} |
            Select-Object -ExpandProperty FileSystemLabel -Unique
        )

        $label = if ($labels.Count -gt 0) {
            $labels -join ', '
        } else {
            '(No Label)'
        }

        if (-not $disk.LogicalSectorSize -or $disk.LogicalSectorSize -le 0) {
            continue
        }

        [PSCustomObject]@{
            Number            = [int]$disk.Number
            VolumeLabel       = [string]$label
            FriendlyName      = [string]$disk.FriendlyName
            SerialNumber      = [string]$disk.SerialNumber
            SizeGB            = [math]::Round($disk.Size / 1GB, 2)
            SizeBytes         = [long]$disk.Size
            LogicalSectorSize = [int]$disk.LogicalSectorSize
            LastLBA           = [long]([math]::Floor(
                                  $disk.Size / $disk.LogicalSectorSize
                                ) - 1)
            BusType           = [string]$disk.BusType
        }
    }

    ConvertTo-Json -InputObject @($result) -Compress
    """

    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            command,
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Unable to enumerate drives:\n" + result.stderr.strip()
        )

    output = result.stdout.strip()
    if not output:
        return []

    parsed = json.loads(output)
    if parsed is None:
        return []
    if isinstance(parsed, dict):
        return [parsed]
    return parsed


# ============================================================
# DISPLAY AND SELECT DRIVE
# ============================================================

def select_drive():
    drives = get_available_drives()

    if not drives:
        print("No USB storage devices found.")
        print("Please connect your SD card and rerun the program.")
        return None

    print("\nAvailable disks:\n")
    print(
        f"{'Number':>6} "
        f"{'Volume Label':<16} "
        f"{'FriendlyName':<26} "
        f"{'SerialNumber':<18} "
        f"{'SizeGB':>8} "
        f"{'SectorSize':>11} "
        f"{'LastLBA':>13}"
    )
    print("-" * 108)

    for drive in drives:
        print(
            f"{drive['Number']:>6} "
            f"{str(drive['VolumeLabel']):<16} "
            f"{str(drive['FriendlyName']):<26} "
            f"{str(drive['SerialNumber']):<18} "
            f"{drive['SizeGB']:>8} "
            f"{drive['LogicalSectorSize']:>11} "
            f"{drive['LastLBA']:>13}"
        )

    available_numbers = {int(drive["Number"]) for drive in drives}

    while True:
        selection = input_with_esc(
            "\nEnter the disk number of your SD card: "
        ).strip()

        try:
            disk_number = int(selection)
        except ValueError:
            print("ERROR: Please enter a valid disk number.")
            continue

        if disk_number not in available_numbers:
            print("ERROR: Invalid disk selection.")
            continue

        return next(
            drive for drive in drives
            if int(drive["Number"]) == disk_number
        )


# ============================================================
# WINDOWS API SETUP
# ============================================================

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.LPVOID,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.HANDLE,
]

kernel32.SetFilePointerEx.restype = wintypes.BOOL
kernel32.SetFilePointerEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_longlong,
    ctypes.POINTER(ctypes.c_longlong),
    wintypes.DWORD,
]

kernel32.ReadFile.restype = wintypes.BOOL
kernel32.ReadFile.argtypes = [
    wintypes.HANDLE,
    wintypes.LPVOID,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    wintypes.LPVOID,
]

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL


# ============================================================
# ADMINISTRATOR CHECK / ELEVATION
# ============================================================

def request_admin_privileges():
    if ctypes.windll.shell32.IsUserAnAdmin():
        print("Administrator privileges: OK\n")
        return

    print("Administrator privileges are required.")
    print("Requesting elevation...\n")

    if getattr(sys, "frozen", False):
        executable = sys.executable
        parameters = subprocess.list2cmdline(sys.argv[1:])
    else:
        executable = sys.executable
        parameters = subprocess.list2cmdline(sys.argv)

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    shell32.ShellExecuteW.argtypes = [
        wintypes.HWND,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        ctypes.c_int,
    ]

    result = shell32.ShellExecuteW(
        None, "runas", executable, parameters, None, 1
    )

    if not result or result <= 32:
        print("ERROR: Unable to obtain Administrator privileges.")
        if result == 1223:
            print("Administrator access was cancelled.")
        elif result == 5:
            print("Administrator access was denied.")
        else:
            print(f"Windows error code: {result}")

        print("\nPlease run the program as Administrator.")
        print("\nPress any key to exit...")
        msvcrt.getch()
        sys.exit(1)

    # The elevated process has been launched.
    # Exit this original process without showing another prompt.

    raise SystemExit(0)


# ============================================================
# HEX DUMP OUTPUT
# ============================================================

def format_hex_dump(data):
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        hex_part = " ".join(f"{byte:02X}" for byte in chunk)
        ascii_part = "".join(
            chr(byte) if 32 <= byte <= 126 else "."
            for byte in chunk
        )
        lines.append(
            f"{offset:08X}  {hex_part:<47}  |{ascii_part}|"
        )
    return "\n".join(lines)


# ============================================================
# SECTOR READING
# ============================================================

def read_sectors(
    disk_number, start_lba, sector_count, sector_size, output_file
):
    byte_offset = start_lba * sector_size
    total_bytes = sector_count * sector_size

    # ReadFile takes a DWORD byte count.
    if total_bytes > 0xFFFFFFFF:
        raise ValueError(
            "Requested read size exceeds the Windows ReadFile limit "
            "(4 GiB - 1). Reduce the sector count."
        )

    print("\n" + "=" * 55)
    print("                 RAW SECTOR READER")
    print("=" * 55)
    print(f"Drive        : PhysicalDrive{disk_number}")
    print(f"Starting LBA : {start_lba}")
    print(f"Ending LBA   : {start_lba + sector_count - 1}")
    print(f"Sector Size  : {sector_size} bytes")
    print(f"Count        : {sector_count}")
    print(f"Total Bytes  : {total_bytes}")
    print(f"Output       : {output_file if output_file else 'Terminal'}")
    print("=" * 55)

    handle = kernel32.CreateFileW(
        rf"\\.\PhysicalDrive{disk_number}",
        0x80000000,  # GENERIC_READ
        0x00000003,  # FILE_SHARE_READ | FILE_SHARE_WRITE
        None,
        3,           # OPEN_EXISTING
        0,
        None,
    )

    invalid_handle = ctypes.c_void_p(-1).value
    if handle == invalid_handle:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        new_position = ctypes.c_longlong()
        if not kernel32.SetFilePointerEx(
            handle, byte_offset, ctypes.byref(new_position), 0
        ):
            raise ctypes.WinError(ctypes.get_last_error())

        buffer = ctypes.create_string_buffer(total_bytes)
        bytes_read = wintypes.DWORD()

        if not kernel32.ReadFile(
            handle,
            buffer,
            total_bytes,
            ctypes.byref(bytes_read),
            None,
        ):
            raise ctypes.WinError(ctypes.get_last_error())

        if bytes_read.value != total_bytes:
            raise IOError(
                f"Short read: expected {total_bytes} bytes, "
                f"received {bytes_read.value} bytes."
            )

        data = buffer.raw[:bytes_read.value]

    finally:
        kernel32.CloseHandle(handle)

    dump = format_hex_dump(data)

    print("\n" + "=" * 55)
    print("                   READ OUTPUT")
    print("=" * 55)

    if output_file:
        with open(output_file, "w", encoding="utf-8", newline="\n") as file:
            file.write(dump)
            file.write("\n")

        print("Read completed successfully.")
        print(f"Output file : {os.path.abspath(output_file)}")
        print(f"Bytes saved : {len(data)}")
    else:
        print(dump)
        print("\nRead completed successfully.")
        print(f"Bytes read: {len(data)}")

    print("=" * 55)


# ============================================================
# MAIN
# ============================================================

def main():
    esc_requested = False

    try:
        request_admin_privileges()

        selected_drive = select_drive()
        if selected_drive is None:
            return

        disk_number = int(selected_drive["Number"])
        last_lba = int(selected_drive["LastLBA"])
        logical_sector_size = int(selected_drive["LogicalSectorSize"])

        start_lba, sector_count, sector_size, output_file = (
            get_read_parameters(last_lba, logical_sector_size)
        )

        read_sectors(
            disk_number,
            start_lba,
            sector_count,
            sector_size,
            output_file,
        )

    except ExitRequested:
        esc_requested = True
        print("\nProgram terminated by user.")

    except Exception as error:
        print(f"\nERROR: {error}")

    finally:
        if not esc_requested:
            print("\nPress any key to exit...")
            msvcrt.getch()


if __name__ == "__main__":
    main()
