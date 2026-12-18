# Automated Digital Microscope

A Fusion 360 design for a digital microscope with automated imaging, image analysis, and zoom. The mechanical model includes the frame, XYZ guide stages, and optical head.

**Full build guide:** wiring, parts list, firmware notes and bench photos are in the [complete Automated Digital Microscope guide on SMB Robotics](https://smbrobotic.com/robotics-build-guides/automated-digital-microscope/).

![Fusion 360 model of the microscope frame, guide stages, and optical head](assets/project.webp)

**Stage** · CAD and simulation

## System overview

```mermaid
flowchart TD
    A["Fusion 360 mechanical assembly"] --> B["Frame and XYZ guide stages"]
    A["Fusion 360 mechanical assembly"] --> C["Camera and optical head"]
    B["Frame and XYZ guide stages"] --> D["Motion and clearance simulation"]
    C["Camera and optical head"] --> D["Motion and clearance simulation"]
    D["Motion and clearance simulation"] --> E["Planned hardware assembly"]
```

## Project notes

- Mechanical simulation explored the planned stage motions and clearances.
- The native Fusion assembly is at the development-checkpoint stage. Physical assembly and fit checks are planned.

## Pin assignments

Pin allocation is pending in the available project records.

## Setup and verification

1. Open the saved Fusion 360 assembly to examine the frame, XYZ stages, and optical head.
2. Review the latest development checkpoint and compare the modeled motion and clearances with the simulation notes.
3. Record the final electronics and pin allocation after actuator and optical-head hardware are selected and a physical assembly is available.

## Configuration notes

- Source revision: MICROSCOPE-LATEST.f3d, SHA-256 prefix 9c307fe944b9, with design_inspection.json 9bb9cf613258.
- The source is a mechanical CAD development checkpoint. No verified assembled electrical system or hardware pin assignment is documented.

## Components

| Component | Use | Verified model or detail |
| --- | --- | --- |
| Base frame | Supports the stage and optical assembly | Modeled assembly. |
| X/Y guide stages | Position the specimen under the optical head | Modeled linear-motion hardware. |
| Z guide stage | Moves the optical carrier on its vertical axis | Modeled linear-motion hardware. |
| Optical-head carrier | Supports the planned lens and camera interface | Mechanical CAD item. Final electronics and pin assignments remain pending. |
| Specimen tray | Positions the specimen under the imaging area | Earlier FreeCAD revision includes a parametric tray module. |

## Release notes

- The Fusion design and simulation are development work. The earlier FreeCAD source revision is separate from the latest Fusion checkpoint.
- The uploaded FreeCAD R2 scripts preserve an earlier parametric development revision. Open them with FreeCAD's Python modules available. The latest Fusion checkpoint is represented by the CAD preview.

## Source files

- [source/cad/r2/assembly.py](source/cad/r2/assembly.py)
- [source/cad/r2/drives.py](source/cad/r2/drives.py)
- [source/cad/r2/feet.py](source/cad/r2/feet.py)
- [source/cad/r2/frame.py](source/cad/r2/frame.py)
- [source/cad/r2/head.py](source/cad/r2/head.py)
- [source/cad/r2/illumination.py](source/cad/r2/illumination.py)
- [source/cad/r2/limits.py](source/cad/r2/limits.py)
- [source/cad/r2/tray.py](source/cad/r2/tray.py)
- [source/cad/r2/xy_guides.py](source/cad/r2/xy_guides.py)

## Project images

![Fusion 360 development checkpoint showing the base, guide stages, and optical head.](assets/docs/fusion-assembly.webp)
*Fusion 360 development checkpoint showing the base, guide stages, and optical head.*

![CAD view from the microscope stage-motion simulation.](assets/docs/stage-simulation.webp)
*CAD view from the microscope stage-motion simulation.*

## Built by SMB Robotics

This project was built and tested by [SMB Robotics](https://smbrobotic.com/), an engineering team in Pakistan. Browse more open builds in our [ESP32 project ideas we have actually built](https://smbrobotic.com/esp32-project-ideas/). Need a custom version? See our [custom robotics services](https://smbrobotic.com/custom-robotics-services/) and [custom PCB design services](https://smbrobotic.com/custom-pcb-design-services/).
