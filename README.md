<img width="1527" height="855" alt="1" src="https://github.com/user-attachments/assets/58655fe2-fede-4118-a4db-99b1970aff8d" />
<img width="1534" height="900" alt="as" src="https://github.com/user-attachments/assets/883a9e62-e334-4bdd-a74b-feb86e3961ac" />
<img width="1537" height="865" alt="2" src="https://github.com/user-attachments/assets/3a335fe1-16c7-4344-94fb-75b12a9125b2" />

# VLFM: Vision-Language Frontier Maps – Custom Smart Home + Garden 3D Robot Simulation

### Custom 3D Demonstration and Project Implementation

**Original Research:** Naoki Yokoyama, Sehoon Ha, Dhruv Batra, Jiuguang Wang, Bernadette Bucher

---
## 👨‍💻 Project Team

This project was developed collaboratively by:

| Team Member | Name | Roll Number |
|---|---|---|
| Member 1 | HASSAAN AHMAD | F23BARIN1E02144 |
| Member 2 | NOOR MUHAMMAD| [F23BARIN1E02121 |

**Project Type:** Final Year / Academic Project

**Department:** [Department Name]

**University:** The Islamia University of Bahawalpur

## ✨ Overview

This project is based on the research concept of Vision-Language Frontier Maps (VLFM), which focuses on enabling robots to navigate unfamiliar environments and locate target objects using semantic understanding.

The original VLFM approach uses occupancy maps generated from depth observations to identify frontiers and combines RGB observations with a pre-trained vision-language model to generate language-grounded navigation values. These values help the robot select promising exploration directions when searching for a requested object.

Building upon this research foundation, we developed a custom interactive 3D Smart Home + Garden Robot Simulation.

Unlike the original Habitat-based research simulation, our custom visual demonstration uses the **Ursina Engine with Panda3D** to create and render an interactive 3D environment.

Our implementation provides a simulated home environment containing multiple rooms, furniture, household objects, outdoor garden areas, and a mobile robot. Users can select target objects, enter text-based navigation commands, monitor robot movement, and observe navigation feedback through a graphical interface.

The main objective is to provide a clear and interactive demonstration of semantic object navigation concepts in a custom-designed 3D environment.

## 🚀 Our Custom Development

We independently developed and added the following features to our 3D demonstration:

### 🏠 1. Smart Home + Garden Environment

A custom 3D environment featuring:

- Multiple indoor rooms.
- Living room and bedroom.
- Kitchen and dining area.
- Bathroom.
- Furniture and household objects.
- Outdoor garden with grass, trees, pathways, and surrounding areas.
- Custom floor textures, walls, room boundaries, and environmental objects.

### 🤖 2. Robot Navigation and Target Selection

A mobile robot simulation with multiple selectable navigation targets.

Available target objects include:

- Desk
- Bookshelf
- Bed
- Toy Box
- Bathtub
- Sofa
- TV
- Piano
- Fridge
- Dining Table
- Red Car
- Blue Car
- Keys
- Ball
- Bag
- Phone

Users can select a target through the graphical interface and initiate a navigation task.

### ⌨️ 3. Text-Based Command System

We added a text input interface for entering navigation commands.

Example:

`bed then fridge`

This allows users to provide sequential target instructions through the command interface.

### 📷 4. Robot Camera Preview

A dedicated camera preview displays the robot's perspective of the environment.

This provides an additional visual representation of the simulated environment from the robot's viewpoint.

### 🗺️ 5. Mini-Map and Navigation Visualization

A mini-map shows the environment as observed by the robot.

The interface also displays target-related feedback and navigation status.

Example:

`BOOKSHELF DETECTED`

`SUCCESS: REACHED THE BOOKSHELF!`

### 🔋 6. Robot Monitoring Dashboard

We added a monitoring interface displaying:

- Battery level.
- Movement speed.
- Elapsed simulation time.
- Distance travelled.
- Current navigation status.

### 🎮 7. Interactive Simulation Controls

The simulation includes the following controls:

| Control | Function |
|---|---|
| Cancel (C) | Cancel the current task |
| Reset (R) | Reset the simulation |
| Slower (-) | Decrease robot speed |
| Faster (+) | Increase robot speed |
| Follow (V) | Enable following camera view |
| Night (N) | Switch to night mode |
| Queue | Enable or disable command queue |
| Low Battery | Low-battery demonstration control |
| Mute (M) | Control simulation audio |

These features make the demonstration more interactive and allow users to observe different aspects of robot navigation.

## 🛠️ Technologies Used

Our custom 3D demonstration is developed using:

- **Python 3.12:** Main programming language.
- **Ursina Engine 8.3.0:** Interactive 3D environment and graphical interface.
- **Panda3D 1.10.16:** 3D rendering engine.
- **Panda3D-Gltf:** 3D model format support.
- **Panda3D-SimplePBR:** Physically based rendering support.
- **Pillow:** Image and texture processing.
- **Additional Python Libraries:** Supporting functionality and dependencies.

Unlike the original Habitat-based simulation, our custom 3D demonstration runs using Ursina and Panda3D.

## 📦 Project Contents

The project package includes:

- Original VLFM source-code structure.
- Mapping modules.
- Navigation policy modules.
- Vision-language-related source modules.
- Configuration files.
- Model weight files.
- Testing files and documentation.
- Custom Ursina-based 3D robot demonstration.

The custom demonstration is located in:

`VLFM_DELIVERY/3D_DEMO/`

Main files:

- `robot_ultimate.py`
- `requirements_ursina.txt`

## 🛠️ Installation

### Getting Started

**System Requirements:**

- Windows 10 or Windows 11 (64-bit).
- Python 3.12 (64-bit).
- Internet connection for initial package installation.
- Compatible graphics drivers.

### Step 1: Install Python 3.12

Download Python 3.12 (64-bit) from:

https://www.python.org/downloads/windows/

Alternatively, use Windows Package Manager:

`winget install --id Python.Python.3.12 --exact --source winget --accept-package-agreements --accept-source-agreements`

Verify the installation:

`py -3.12 --version`

### Step 2: Extract the Project

Extract the supplied project ZIP file.

Open the following directory:

`VLFM_DELIVERY/3D_DEMO/`

Open PowerShell inside this folder by entering `powershell` in the File Explorer address bar and pressing Enter.

### Step 3: Create a Virtual Environment

Run:

`py -3.12 -m venv .venv`

This creates an isolated Python environment inside the 3D_DEMO folder.

### Step 4: Upgrade pip

Run:

`.\.venv\Scripts\python.exe -m pip install --upgrade pip`

### Step 5: Install Required Dependencies

Run:

`.\.venv\Scripts\python.exe -m pip install -r requirements_ursina.txt`

This installs Ursina, Panda3D, and all other dependencies specified in the requirements file.

### ▶️ Running the 3D Simulation

Once installation is complete, execute:

`.\.venv\Scripts\python.exe robot_ultimate.py`

The custom 3D Smart Home + Garden Robot Simulation will launch in a separate window.

### Running the Simulation Again

For subsequent executions, open PowerShell inside the `3D_DEMO` folder and run:

`.\.venv\Scripts\python.exe robot_ultimate.py`

There is no need to reinstall the dependencies each time.

## 📌 Important Notes

- The custom 3D demonstration uses Ursina and Panda3D instead of Habitat for its interactive visualization.
- The original VLFM source code is included separately in the project package.
- The custom 3D demo is a separately developed simulation and does not automatically execute the complete original VLFM research pipeline.
- Running this demo does not require downloading the original HM3D or MP3D datasets.
- The Ursina demonstration uses its own requirements file and Python virtual environment.
- The original VLFM research implementation has separate dependencies and evaluation procedures.

## 🎯 Future Development Possibilities

The project provides a foundation for further development in:

- More advanced autonomous robot navigation.
- Vision-based object recognition.
- Improved semantic understanding.
- Dynamic obstacle detection and avoidance.
- More realistic indoor and outdoor environments.
- Integration of vision-language models with the custom 3D simulation.
- Real-world mobile robot integration.

---

## 📰 Original Research, License and Credits

This project is based on the research and publicly available source code of:

**VLFM: Vision-Language Frontier Maps for Zero-Shot Semantic Navigation**

**Original Authors:**

- Naoki Yokoyama
- Sehoon Ha
- Dhruv Batra
- Jiuguang Wang
- Bernadette Bucher

**Official GitHub Repository:**

https://github.com/rai-opensource/vlfm

**Original Project Website:**

https://naoki.io/vlfm/

**Research Paper:**

https://arxiv.org/abs/2312.03275

**Conference:** IEEE International Conference on Robotics and Automation (ICRA), 2024.

**License:** The original VLFM repository is released under the MIT License. Please refer to the included LICENSE file for its terms.

The original VLFM research and source code are credited to their respective authors and contributors. The custom Smart Home + Garden 3D environment, Ursina-based visualization, robot interface, target-selection controls, text-command interface, monitoring dashboard, and other project-specific modifications were developed separately as part of our implementation.

### Citation

If you use the original VLFM research, please cite:

```bibtex
@inproceedings{yokoyama2024vlfm,
  title={VLFM: Vision-Language Frontier Maps for Zero-Shot Semantic Navigation},
  author={Naoki Yokoyama and Sehoon Ha and Dhruv Batra and Jiuguang Wang and Bernadette Bucher},
  booktitle={International Conference on Robotics and Automation (ICRA)},
  year={2024}
}
```
