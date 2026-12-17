# Card Utility

A Windows-based SD card utility for low-level sector access and storage management.

Currently, the project includes a **Reader** utility for reading raw sectors directly from SD cards. A **Writer** utility is planned for future development.

## Project Structure

```text
Card Utility/
│
├── README.md
│
├── Reader/
│   ├── read_sector.py
│   └── read_sector.exe
│
└── Writer/
    └── (Future Development)
```

## 1. Reader

The Reader utility allows users to read raw sectors from USB-connected SD cards using their Logical Block Address (LBA).

### Features

- **USB Drive Detection:** Automatically detects connected USB storage devices.
- **Drive Selection:** Displays disk information, including volume label, device name, capacity, logical sector size, and Last LBA.
- **Administrator Privileges:** Requests elevated permissions when required to access physical drives.
- **Configurable Sector Reading:** Allows users to specify:
  - Sector size
  - Starting LBA
  - Number of sectors to read
- **Capacity Validation:** Prevents read operations from exceeding the available card capacity.
- **Hexadecimal Output:** Displays sector contents in hexadecimal and ASCII format.
- **File Export:** Saves the hexadecimal dump to a text file.
- **Input Handling:** Supports Esc to terminate the program at input prompts.

### Requirements

- Windows 10 / Windows 11
- Python 3.x (for running the Python script)
- Administrator privileges
- USB SD card reader
- SD card connected through the USB reader

### Usage

**Option 1: Executable**

Run `read_sector.exe`. Administrator privileges will be requested automatically if needed.

**Option 2: Python Script**

Run the following command:

```powershell
python read_sector.py
```

Run from an Administrator terminal if prompted or required.

### Reading Workflow

1. Connect the SD card through a USB card reader.
2. Launch the Reader utility.
3. Select the appropriate USB disk.
4. Enter the sector size (or press Enter to use the detected logical sector size).
5. Enter the starting LBA.
6. Enter the number of sectors to read.
7. Specify an output filename or press Enter to display the output in the terminal.

### Output Format

The Reader generates a human-readable hexadecimal dump containing:

- Byte offset
- Hexadecimal representation
- ASCII representation

Example:

```text
00000000  48 65 6C 6C 6F 20 57 6F 72 6C 64       |Hello World|
00000010  00 01 02 03 04 05 06 07 08 09          |..........|
```

**Note:** The current Reader exports a hexadecimal text dump, not a raw binary image.

### Safety

The Reader opens physical disks with read-only access. It does not modify, format, or write data to the SD card.

Always verify the selected disk before initiating a read operation.

---

## 2. Writer

<em>Planned – Future Development</em>

The Writer utility will extend the Card Utility project with raw-sector writing capabilities.

Further functionality and implementation details will be documented when development begins.

---

## License

To be decided.
