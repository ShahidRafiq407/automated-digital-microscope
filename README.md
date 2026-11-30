# Automated Digital Microscope

A Fusion 360 design for a digital microscope with automated imaging, image analysis, and zoom. The mechanical model includes the frame, XYZ guide stages, and optical head.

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

## Setup and verification

1. Open the saved Fusion 360 assembly to examine the frame, XYZ stages, and optical head.
2. Review the latest development checkpoint and compare the modeled motion and clearances with the simulation notes.
3. Record the final electronics and pin allocation after actuator and optical-head hardware are selected and a physical assembly is available.

## Configuration notes

- Source revision: MICROSCOPE-LATEST.f3d, SHA-256 prefix 9c307fe944b9, with design_inspection.json 9bb9cf613258.
- The source is a mechanical CAD development checkpoint. No verified assembled electrical system or hardware pin assignment is documented.
