# JARVIS Robotic Arm — Project Requirements

## 1. Project Overview

Build a compact, desk-mounted robotic arm inspired by JARVIS. The primary purpose is to hold and position a smartphone using controlled mechanical movements.

The design should be economical, modular, reliable, and suitable for home use.

## 2. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Hold a smartphone securely | Must |
| FR-02 | Rotate the arm horizontally using powered base yaw | Must |
| FR-03 | Move the arm vertically using powered elbow pitch | Must |
| FR-04 | Support manual smartphone tilt adjustment | Must |
| FR-05 | Counterbalance the arm using an adjustable spring | Must |
| FR-06 | Allow controlled movement through a microcontroller | Must |
| FR-07 | Support future functionality and expansion | Should |

## 3. Mechanical Requirements

| Parameter | Initial Target |
|---|---|
| Base rotation | 180 degrees total |
| Upright pivot height | 200 mm |
| Upper arm length | 150 mm, pivot to pivot |
| Upper arm operating range | 50–70 degrees from horizontal |
| Phone orientation | Manually adjustable |
| Base support | Bearing-supported rotating platform |
| Counterbalance | Adjustable extension spring |
| Main structure | 3D-printed components with metal reinforcement |
| Manufacturing method | FDM 3D printing and standard hardware |

## 4. Electronics and Actuation

| Component | Intended Purpose |
|---|---|
| RDS3115 servo | Base yaw movement |
| MG996R servo | Elbow pitch movement |
| Arduino-compatible controller | Motion control |
| Regulated power supply | Servo power |
| Limit switches | Motion boundary detection |

Component selection and electrical ratings must be validated before assembly.

## 5. Design Constraints

- Maximum 3D printer build volume: 256 × 256 × 256 mm.
- Prefer commonly available and economical components.
- Use metal shafts, bearings, and fasteners at structural joints.
- Avoid using servo output shafts as primary structural supports.
- Keep servo power separate from the controller's logic supply.
- Make the base suitable for secure desk mounting.
- Design components for straightforward assembly and maintenance.

## 6. Safety Requirements

- Include physical mechanical travel stops.
- Prevent excessive servo loading and prolonged stall conditions.
- Protect accessible pinch points.
- Include a physical servo power cutoff.
- Secure the phone against accidental release.
- Validate structural strength and stability before normal operation.

## 7. Validation Requirements

The completed prototype must be tested for:

- Smartphone holding capacity.
- Arm movement across the intended operating range.
- Base rotation and mechanical clearance.
- Counterbalance performance.
- Structural stability and deflection.
- Servo temperature and power consumption.
- Limit switch and emergency power cutoff operation.

## 8. Assumptions and Items to Validate

The following are preliminary design inputs, not verified final specifications:

- Smartphone mass and center of gravity.
- Complete phone holder and wrist assembly mass.
- Printed component mass.
- Actual arm center of gravity.
- Servo torque under operating conditions.
- Spring rate, preload, and attachment geometry.
- Base dimensions and stability.
- Power supply capacity and thermal performance.

These values will be refined using Fusion 360 mass properties, engineering calculations, and physical testing.

## 9. Current Project Status

The initial architecture and actuator choices are established. Early Fusion 360 parts are being developed as separate files, followed by subsystem assemblies and a master assembly. The base plate, bearing race, and yaw deck have been reported saved; the user-created mast is in progress, and the upper arm still needs Fusion confirmation. See [CAD status](cad-status.md).

The complete assemblies, exact hardware interfaces, CAD mass properties, refined calculations, and physical validation are still pending. No physical testing is claimed.
