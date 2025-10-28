# Timeline
A desktop application built in Python (Tkinter) for managing characters, locations and events in a visual timeline.

---

## Features
- Manage characters with color, notes and images.
- Manage locations with notes and images.
- Add events linked to characters and locations.
- Timeline view that visually displays all events by date.
- Search, filter and highlight by character, location or keyword.
- Save and load projects as .json files.

The app runs entirely on the standard Python library no external dependencies are required.

---

## Requirements
- Python 3.10 or newer.
- Works on Linux, Windows and macOS.

---

## Installation Instructions
1. Clone the repository.
if you are using Git:
```bash
git clone https://github.com/sedraAD/Timeline.git
cd Timeline
```

Or if you downloaded the ZIP file:
```bash
unzip Timeline.zip
cd Timeline
```

2. Verify Python installation.
Make sure you have Python 3.10+ installed.
```bash
python3 --version
```

If pyhton is not installed in your system:
#### On ubuntu/Debian:
```bash
sudo apt update
sudo apt install python3 python3-pip
```

#### On Fedora:
```bash
sudo dnf install python3 python3-pip
```

#### On windows/macOS:
-Go to python.org/downloads
-Download the latest Python 3 version


3. Install Tkinter (if missing).
This project uses only the built in Tkinter module. If Tkinter is missing install it manually.

#### On ubuntu/Debian:
```bash
sudo apt-get install python3-tk
```

#### On Fedora:
```bash
sudo dnf install python3-tkinter
```

#### On windows/macOS:
Tkinter is included automatically with the standard Python installer.

---

## How to run
From the project root folder (where `run.py` is located),
run:
```bash
python3 run.py
```

The main application window will open.
You can now:
- Add or edit characters, locations and events.
- View events in the Timeline view.
- Search, filter and highlight specific entities.
- Save your work be pressing the Save button- the app remembers the last opened project.

---

## Project structure
```
Timeline/
├─ run.py                # Entry point – launches the application
├─ README.md             # Documentation file
└─ src/
   └─ timeline/
      ├─ app/
      │  └─ main.py         # Main app window and startup logic
      ├─ core/
      │  ├─ models.py       # Data models for Character, Location, Project
      │  ├─ store.py        # Load/save project data in JSON format
      │  ├─ prefs.py        # Handles last opened project path
      │  └─ validators.py   # Input validation
      └─ ui/
         ├─ shell.py         # UI navigation and tab container
         ├─ theme.py         # Global theme and styling
         ├─ dialogs.py       # Input dialogs for entities and events
         ├─ images.py        # Thumbnail and image popup utilities
         ├─ entity_views.py  # Shared view for Characters and Locations
         ├─ events_view.py   # Event management and details popup
         └─ timeline_view.py # Visual timeline canvas view
```

---

## Saving and loading Projects
All data is stored in a structured JSON/format on disk. When you close the app, the current project path is remembered using a small hidden file in your home directory:
```
~/timeline_last
```
When you restart the application, it automatically reopens the last project if available.

---

## Author
Sedra Abou Daher, 2025
Course: PA1414 - individuellt programvaruproject
