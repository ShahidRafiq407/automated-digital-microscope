# Automated Digital Microscope

A Fusion 360 design for a digital microscope with automated imaging, image analysis, and zoom. The mechanical model includes the frame, XYZ guide stages, and optical head.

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
