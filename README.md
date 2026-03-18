# Lab1 Vacuum Agent Project

## 1. Project Purpose
This project simulates a vacuum-cleaner agent in a grid world using a Tkinter GUI. You can test three agents:
- `MyVacuumAgent` (custom implementation)
- `RandomVacuumAgent`
- `ReactiveVacuumAgent`

The main entry point is `run_lab1.py`, which launches the GUI and simulation controls.

## 2. Compile Requirements
This project is written in Python, so **no compile/build step is required**.

You only need to:
1. Create and activate a Python virtual environment.
2. Install required packages.
3. Run the launcher script.

## 3. Prerequisites
- Python 3.10+ (tested with Python 3.13)
- `pip`
- Tkinter support (usually included with standard Python on Windows)

## 4. Setup
Run from the project root folder.

### Windows (PowerShell)
```powershell
# 1) Create venv (skip if .venv already exists)
python -m venv .venv

# 2) Activate venv
.\.venv\Scripts\Activate.ps1

# 3) Install packages
python -m pip install --upgrade pip
pip install ipython numpy
```

### macOS/Linux (bash/zsh)
```bash
# 1) Create venv
python3 -m venv .venv

# 2) Activate venv
source .venv/bin/activate

# 3) Install packages
python -m pip install --upgrade pip
pip install ipython numpy
```

## 5. Run the Project
From the project root:

```powershell
python run_lab1.py
```

or explicitly with the venv interpreter:

```powershell
.\.venv\Scripts\python.exe run_lab1.py
```

The GUI window will open with controls:
- `Prepare`: create/reset environment
- `Run`: continuous simulation
- `Stop`: stop simulation
- `Step`: run one action step
- `Clear Log`: clear log output

## 6. How to Test Task 1 and Task 2

### Task 1 (no obstacles)
1. Select agent: `MyVacuumAgent`
2. Set obstacle/wall bias: `0.0`
3. Choose map size (for example `10x10`)
4. Click `Prepare`, then `Run`
5. Verify behavior:
   - cleans all reachable dirt
   - explores map systematically
   - returns to home and halts

### Task 2 (with obstacles)
1. Select agent: `MyVacuumAgent`
2. Set obstacle/wall bias: `0.1` (or higher for stress test)
3. Suggested size: `15x15`
4. Click `Prepare`, then `Run`
5. Verify behavior:
   - detects walls via bump percept
   - updates internal map with obstacles
   - uses BFS pathfinding to navigate around walls

## 7. Quick Verification Commands
```powershell
# Syntax/import quick check
.\.venv\Scripts\python.exe -c "import lab1.myvacuumagent; print('Import successful')"

# Launch full GUI simulation
.\.venv\Scripts\python.exe run_lab1.py
```

## 8. Key Files
- `run_lab1.py`: launcher
- `lab1/__init__.py`: GUI and simulation setup
- `lab1/vacuum.py`: environment and percept/action definitions
- `lab1/myvacuumagent.py`: custom agent logic
- `lab1/randomvacuumagent.py`: baseline random agent
- `lab1/reactivevacuumagent.py`: simple reactive baseline

## 9. Common Troubleshooting
- If activation is blocked in PowerShell:
  - run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once
- If image loading fails:
  - run from project root so `images/` paths resolve
- If Tkinter error appears:
  - reinstall Python with Tk support enabled
