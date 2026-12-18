# SD Card Sector Reader

A Windows utility for reading raw sectors directly from SD cards connected through a USB card reader.

The utility provides LBA-based sector access and displays the retrieved data in hexadecimal and ASCII format.

## Files

| File               | Description                   |
| ------------------ | ----------------------------- |
| `read_sectors.py`  | Python source code            |
| `read_sectors.exe` | Standalone Windows executable |

## Features

- **USB Drive Detection:** Automatically identifies connected USB storage devices.
- **Drive Information:** Displays disk number, volume label, device name, capacity, logical sector size, and Last LBA.
- **Administrator Elevation:** Requests Administrator privileges when necessary.
- **Configurable Sector Reading:** Specify the sector size, starting LBA, and number of sectors.
- **Capacity Validation:** Prevents reads beyond the physical disk's reported capacity.
- **Hexadecimal Dump:** Displays data with byte offsets, hexadecimal values, and ASCII representation.
- **Text File Export:** Saves the hexadecimal dump to a `.txt` file.
- **Input Handling:** Supports Esc to exit at input prompts.

## Requirements

- Windows 10 / Windows 11
- USB SD card reader
- Connected SD card
- Administrator privileges for physical disk access

Python 3.x is required only when running the `.py` version.

## Usage

### Option 1: Executable

Run:

```powershell
read_sectors.exe
```

Administrator privileges will be requested automatically if required.

### Option 2: Python

Run:

```powershell
python read_sectors.py
```

## Reading Procedure

1. Connect the SD card to the computer using a USB card reader.
2. Launch the Reader utility.
3. Select the appropriate USB disk from the displayed list.
4. Enter the sector size or press Enter to use the detected logical sector size.
5. Enter the starting LBA.
6. Enter the number of sectors to read.
7. Specify an output filename to save the hexadecimal dump, or press Enter to display it in the terminal.

## Output Format

The output contains three fields:

- **Offset:** Byte offset within the retrieved data.
- **Hex:** Hexadecimal representation of the bytes.
- **ASCII:** Printable ASCII representation of the bytes.

Example:

```text
00000000  48 65 6C 6C 6F 20 57 6F 72 6C 64       |Hello World|
00000010  00 01 02 03 04 05 06 07 08 09          |..........|
```

## Partition Scheme Compatibility

The Reader operates directly on physical disk sectors and does not depend on partition-table interpretation.

It can read SD cards using:

- MBR partitioning
- GPT partitioning
- Unpartitioned storage

## Safety

- The utility opens physical disks with read-only access.
- It does not modify, format, or write data to the SD card.
- Always verify the selected disk and requested LBA range before reading.

**Note:** The current implementation exports a human-readable hexadecimal text dump, not a raw binary image.
