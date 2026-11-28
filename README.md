# JARVIS Robotic Arm

A personal robotic phone arm project inspired by JARVIS.

## Start Here

The JARVIS Mac and iPhone codebase lives in `app/`. Read `app/README.md` for setup, including downloading the Piper voice model files into `app/models/piper/`, and run its tests with:

```sh
app/.venv/bin/python -m unittest discover -s app/tests -t app
```

## Project Goals

- Build a robotic arm to hold and position a smartphone.
- Use 3D-printed mechanical components wherever practical.
- Use metal shafts, bearings, and fasteners for structural support.
- Implement powered base yaw and elbow pitch.
- Use a mechanical counterbalance to reduce actuator load.
- Keep the design economical, modular, and maintainable.

## Current Design Baseline

| Parameter | Value |
|---|---|
| Base rotation | 180 degrees total |
| Upright pivot height | 200 mm |
| Small arm length | 150 mm |
| Small arm operating range | 50–70 degrees from horizontal |
| Base actuator | RDS3115 |
| Elbow actuator | MG996R |
| Phone tilt | Manual friction hinge |
| Counterbalance | Adjustable extension spring |
| Main structure | 3D-printed components with metal reinforcement |

## Repository Structure

- `docs/` - Design documentation and engineering calculations
- `cad/fusion360/` - Native Fusion 360 design files
- `cad/exports/` - STEP and other exported CAD files
- `cad/drawings/` - Dimensioned engineering drawings
- `electronics/` - Wiring and firmware
- `prototype/` - Prototype information and test results

## Design Status

Initial mechanical design baseline established.

Detailed CAD design and mass-property calculations pending.

## Safety

The design is not physically validated until the assembled hardware has passed appropriate load, electrical, and motion tests.
