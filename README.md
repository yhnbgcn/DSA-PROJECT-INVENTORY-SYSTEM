# DSA-PROJECT-INVENTORY-SYSTEM
ENGINVENTORY DSA PROJECT FINALS 2026

# stox.

An offline Windows desktop app for the School of Engineering

Students and faculty borrow lab equipment and tools. Admins manage the inventory. 

Built with Python 3.11, PySide6, SQLite and Pillow.

> The app is branded **stox.**

---

## 1. Installing on a Windows PC

Requirements: Windows 10 or 11 (64-bit).

1. Double-click `stox_Setup_1.0.0.exe`.
2. If Windows shows **"Windows protected your PC"**, click **More info**, then
   **Run anyway**. This happens because the installer is not code-signed.
3. Accept the defaults (installs to `C:\Program Files\stox`). Tick **Create a desktop icon** if
   you want one, keep **Launch stox.** ticked, and click **Finish**.
4. Sign in with a demo account (section 4). The first launch creates the database and sample items.

Uninstall: Windows **Settings > Apps > stox. > Uninstall**. Your data stays in
`%LOCALAPPDATA%\EngInventory`; delete that folder for a full clean-up.

## 2. Running from source (developer mode)

```
pip install -r requirements.txt
python src\main.py              # start the app
python src\main.py --selftest   # quick check in a temporary folder
python src\main.py --reset-admin   # forgot the password: sets admin / admin123
python -m pytest                # unit, service and UI tests
```

Run all commands from the project root (The folder that contains `src`).

## 3. Building the installer

1. Install the build tools: `pip install -r requirements.txt` (includes PyInstaller) and
   [Inno Setup 6](https://jrsoftware.org/isinfo.php).
2. Build the program (folder mode):
   ```
   pyinstaller --noconfirm build\EngInventory.spec
   ```
   
   Result: `dist\stox\stox.exe`. Run it once on the build PC to check it starts.
   
3. Build the installer:
   ```
   iscc build\installer.iss
   ```
   
   Result: `dist_installer\stox_Setup_1.0.0.exe`.

## 4. Demo accounts (created on first run)

| Username  |   Password    |         Role          |
|-----------|---------------|-----------------------|
| `admin`   | `admin123`    | Admin (full access)   |
| `student` | `student123`  | Student               |
| `faculty` | `faculty123`  | Faculty               |


Students and faculty can also click **Create account** on the sign-in screen. Passwords are
stored only as salted PBKDF2-HMAC-SHA256 hashes.

## 5. Where things are stored

|         What          |                        Location                         |
|-----------------------|---------------------------------------------------------|
| Program               | `C:\Program Files\stox\`                                |
| Database              | `%LOCALAPPDATA%\EngInventory\inventory.db`              |
| Photos and thumbnails | `%LOCALAPPDATA%\EngInventory\images\` & `thumbnails\`   |
| Backups               | `%LOCALAPPDATA%\EngInventory\backups\`                  |
| Log                   | `%LOCALAPPDATA%\EngInventory\logs\app.log`              |


Set the environment variable `ENGINVENTORY_DATA_DIR` to use a different data folder.

## 6. Troubleshooting

| Problem                                     | Fix                                                                                                |
|---------------------------------------------|----------------------------------------------------------------------------------------------------|
| "Wrong username or password" for `admin`    | Close the app and delete %LOCALAPPDATA%\EngInventory (erases all data), or run `python src\main.py`|
| Deleted the data folder but old data is     | Python from the Microsoft Store redirects AppData. Run `python src\main.py --reset-admin` to print |
| still there                                 | the real database path, or set `ENGINVENTORY_DATA_DIR=C:\stoxdata`.                                |
| "stox. is already running"                  | Only one copy may run. Close the other window (check Task Manager).                                |
| Installer is blocked by SmartScreen         | Click **More info > Run anyway**.                                                                  |
| Photo rejected                              | Use only JPG or PNG, 2 MB or smaller.                                                              |

## 7. Project layout

```
src/main.py          entry point
src/db/              schema.sql, db_manager 
src/dsa/             hash table, avl tree, trie, queue, stack, min-heap, linked list, merge sort, binary search
src/models/          borrow, item, user
src/services/        items, borrowing, auth, images, reports, backup, profile, benchmark
src/ui/              pages, dialogs, theme
build/               EngInventory.spec (PyInstaller), installer.iss (Inno Setup)
docs/                user manual, complexity tables, report, powerpoint, video presentation
assets/icons/        app.png, app.ico
```

## 8. Data structures and algorithms

| #  | Structure        | Used for                                          |
|----|------------------|---------------------------------------------------|
| D1 | Hash table       | Item lookup by ID or serial number                |
| D2 | AVL tree         | Sorted browse listing, name-prefix range search   |
| D3 | Trie             | Search-box autocomplete                           |
| D4 | Queue            | First-come-first-served waitlist per item         |
| D5 | Stack            | Undo of the last return                           |
| D6 | Min-heap         | Overdue list, most overdue first                  |
| D7 | Linked list      | Active loans store                                |
| D8 | Merge sort       | Report exports and column sorting (stable)        |
| D9 | Binary search    | Date-range slice of the history report            |

Full complexity table is located in `docs/COMPLEXITY.md`.
