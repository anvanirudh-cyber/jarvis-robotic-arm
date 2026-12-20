# JARVIS Robotic Arm — Engineering Calculations

## 1. Purpose

This document consolidates preliminary engineering calculations for the JARVIS Robotic Arm.

The calculations are intended to guide mechanical design, actuator selection, spring sizing, structural design, and power supply selection.

**Important:** These are preliminary calculations based on estimated component masses and conceptual geometry. They must be updated using Fusion 360 mass properties and actual component specifications before finalizing the design.

The current Fusion work has not supplied verified CAD mass or center-of-gravity results. The mass inputs and outputs below remain estimates/calculations from those estimates; they are not CAD-derived. Some early part geometry and interfaces have since changed. See [CAD status](cad-status.md) for the current model state. Recalculate once the relevant parts and assemblies are confirmed and their material assignments are known.

## 2. Design Inputs and Assumptions

### 2.1 Estimated Component Masses

| Component | Estimated Mass | Source |
|---|---:|---|
| iPhone 18 Pro | 211 g | Preliminary estimate |
| Magnetic phone mount | 69.8 g | User-provided measurement |
| Clamp and manual friction hinge | 80 g | Estimate |
| Wrist hardware and wiring | 20 g | Estimate |
| Upper arm | 120 g | Estimate |
| **Total distal assembly** | **380.8 g** | Calculated |

The distal assembly consists of the phone, mount, clamp/hinge, and wrist hardware.

### 2.2 Preliminary Geometry

| Parameter | Value |
|---|---:|
| Upper arm pivot-to-pivot length | 150 mm |
| Upper arm center of gravity assumption | 75 mm from elbow |
| Upright height to elbow pivot | 200 mm |
| Upper arm operating range | 50–70° from horizontal |
| Nominal operating angle | 60° |
| Target spring assistance | 70% |
| Assumed spring moment arm | 40 mm |

The upper arm center of gravity is initially assumed to be at its midpoint. This must be replaced with the actual CAD-derived center of gravity.

## 3. Elbow Gravitational Torque

### 3.1 Calculation Method

The gravitational torque at the elbow is estimated using:

T = g × cos(θ) × [m₁ × L₁ + m₂ × L₂]

Where:

- T = gravitational torque (N·m)
- g = gravitational acceleration (9.81 m/s²)
- θ = upper arm angle from horizontal
- m₁ = distal assembly mass (0.3808 kg)
- L₁ = distal assembly distance from elbow (0.150 m)
- m₂ = upper arm mass (0.120 kg)
- L₂ = upper arm center of gravity distance (0.075 m)

### 3.2 Calculated Torque

| Arm Angle | Static Gravitational Torque | Torque at 1.5× Planning Factor |
|---|---:|---:|
| 50° | 0.417 N·m | 0.625 N·m |
| 60° | 0.324 N·m | 0.486 N·m |
| 70° | 0.222 N·m | 0.333 N·m |

The 1.5× factor is a preliminary planning allowance, not a verified dynamic or safety factor.

### 3.3 Observations

- The highest gravitational torque occurs at the lowest operating angle.
- The elbow actuator must be evaluated against the worst-case operating position.
- Actual torque will change with the final arm mass and center of gravity.
- Acceleration, friction, linkage geometry, and mechanical losses must also be considered.

## 4. Spring Counterbalance Calculations

### 4.1 Design Objective

The initial objective is to counterbalance approximately 70% of the gravitational torque.

This should reduce the torque required from the MG996R servo.

### 4.2 Required Spring Force

For an assumed perpendicular spring moment arm of 40 mm:

Spring force = (0.70 × Gravitational torque) / 0.040

| Arm Angle | Gravitational Torque | Target Spring Force |
|---|---:|---:|
| 50° | 0.417 N·m | 7.30 N |
| 60° | 0.324 N·m | 5.67 N |
| 70° | 0.222 N·m | 3.88 N |

### 4.3 Remaining Elbow Torque

With 70% gravitational torque assistance, approximately 30% remains for the actuator to overcome under static conditions.

| Arm Angle | Remaining Static Torque |
|---|---:|
| 50° | 0.125 N·m |
| 60° | 0.097 N·m |
| 70° | 0.067 N·m |

### 4.4 Spring Selection — Pending

The spring cannot be selected using these force values alone.

The following must be established in Fusion 360:

- Spring anchor position on the upright.
- Spring anchor position on the upper arm.
- Spring length at different arm angles.
- Perpendicular moment arm throughout the operating range.
- Spring extension and preload.
- Required spring rate.
- Maximum spring force and allowable extension.

The final spring should provide useful counterbalance throughout the full operating range without creating excessive force or an unstable movement tendency.

## 5. Elbow Servo and Linkage

### 5.1 Selected Actuator

Initial actuator: MG996R servo.

Published specifications commonly associated with the MG996R include approximately 11 kg·cm stall torque at 6 V.

Conversion:

11 kg·cm × 0.0980665 = approximately 1.08 N·m.

**Important:** This is stall torque, not recommended continuous operating torque. Actual performance depends on the servo variant, supply voltage, temperature, and loading conditions.

### 5.2 Preliminary Linkage Geometry

| Parameter | Initial Range |
|---|---:|
| Servo horn radius | 10–12 mm |
| Upper arm crank radius | 25–35 mm |
| Pushrod length | 70–100 mm |

Initial CAD exploration values:

- Servo horn radius: 11 mm.
- Upper arm crank radius: 30 mm.
- Pushrod length: 70–100 mm.

### 5.3 Illustrative Pushrod Force

For an idealized geometry with a 30 mm arm-side crank and a 50° arm position:

- Estimated pushrod force without spring assistance: approximately 13.9 N.
- Estimated pushrod force with 70% spring assistance: approximately 4.17 N.
- Idealized servo torque with an 11 mm horn: approximately 0.153 N·m without spring assistance and 0.046 N·m with spring assistance.

These values assume favorable force directions and simplified linkage geometry.

Actual pushrod force and servo torque must be calculated from the instantaneous linkage angles and perpendicular moment arms at each position.

### 5.4 Linkage Validation

The Fusion 360 design must verify:

- Linkage geometry throughout the entire movement range.
- Minimum and maximum transmission angles.
- Distance from dead-center positions.
- Pushrod clearance.
- Servo horn clearance.
- Maximum actuator torque.
- Mechanical stops independent of servo travel limits.

## 6. Structural Shaft Preliminary Assessment

### 6.1 Initial Concept

An 8 mm metal shaft was considered for the elbow pivot.

The shaft should be supported by bearings or bushings, preferably on both sides of the arm.

The servo should drive the arm through a linkage rather than act as the structural pivot.

### 6.2 Illustrative Bending Comparison

For an illustrative cantilever calculation:

- Applied force: 14.7 N.
- Overhang: 20 mm.
- Bending moment: 0.294 N·m.

Using the simplified circular-shaft bending stress equation:

σ = 32 × M / (π × d³)

| Shaft Diameter | Approximate Bending Stress |
|---|---:|
| 4 mm | 46.8 MPa |
| 6 mm | 13.9 MPa |
| 8 mm | 5.85 MPa |

This comparison is illustrative only. It does not account for bearing support, stress concentrations, fatigue, shaft material, or the actual loading arrangement.

Final shaft selection must consider:

- Actual shaft support geometry.
- Bearing spacing.
- Bending and shear loads.
- Deflection.
- Material properties.
- Fastener and retaining arrangements.

## 7. Base Yaw Actuator and Rotation

### 7.1 Selected Actuator

Initial actuator: RDS3115 servo.

Published specifications vary by version. Previously identified specifications include:

| Supply Voltage | Published Stall Torque |
|---|---:|
| 5 V | 15 kg·cm |
| 6.8 V | 17 kg·cm |

These values must be checked against the exact servo variant purchased.

Stall torque must not be treated as continuous operating torque.

### 7.2 Yaw Torque Calculation Method

The yaw mechanism must accelerate and decelerate the complete rotating assembly.

Rotational inertia:

I = Σ(m × r²)

Required acceleration torque:

T = I × α

Where:

- I = rotational moment of inertia (kg·m²)
- m = component mass (kg)
- r = perpendicular distance from the yaw axis (m)
- α = angular acceleration (rad/s²)

Additional torque is required to overcome bearing friction, cable resistance, and other mechanical losses.

### 7.3 Illustrative Example

For a hypothetical 1 kg rotating mass located 100 mm from the yaw axis:

I = 1 × 0.1² = 0.01 kg·m²

At an angular acceleration of 1 rad/s²:

T = 0.01 × 1 = 0.01 N·m

This is only an illustrative example. Actual yaw torque cannot be established until the rotating assembly mass distribution and intended acceleration are known.

### 7.4 Yaw Design Validation

- Determine the complete rotating assembly mass.
- Obtain component center-of-gravity positions from Fusion 360.
- Calculate rotational inertia around the yaw axis.
- Select a suitable bearing and turntable.
- Establish gear ratio and servo travel.
- Include mechanical travel stops.
- Design cable routing to avoid twisting or snagging.

## 8. Electrical Power Budget

### 8.1 Preliminary Servo Current Assumptions

| Component | Estimated Current |
|---|---:|
| RDS3115 | 2.2 A |
| MG996R | 2.5 A |
| **Combined planning current** | **4.7 A** |

These are conservative planning assumptions, not measured operating currents or guaranteed manufacturer maximums.

### 8.2 Preliminary Power Supply Target

For a regulated 6 V servo supply:

Power = Voltage × Current

6 V × 4.7 A = 28.2 W

With a 25% planning margin:

4.7 A × 1.25 = 5.875 A

6 V × 5.875 A = 35.25 W

Initial power supply target:

- Regulated 6 V output.
- Approximately 6 A transient current capability.
- Adequate thermal performance.
- Protection against overload and short circuits.

### 8.3 Power Architecture

The intended architecture is:

1. USB-C PD/PPS power source.
2. Suitable trigger or negotiation module.
3. Regulated DC-DC buck converter for servo power.
4. Separate regulated logic supply for the Arduino-compatible controller.
5. Common ground between the servo and controller circuits.

Servo current must not be supplied through the Arduino board or a solderless breadboard.

The power supply, wiring, connectors, and converter must be validated under actual servo loads.

## 9. Stability and Base Design

The base must resist tipping and movement during arm operation.

The design should account for:

- Complete assembly mass.
- Horizontal reach of the phone and arm.
- Center of gravity.
- Base footprint.
- Desk attachment points.
- Maximum external forces.
- Dynamic movement and acceleration.

The preferred approach is to secure the base mechanically to the desk rather than rely only on ballast.

Final stability calculations require the completed CAD assembly and actual mounting geometry.

## 10. Summary of Preliminary Calculations

| Area | Preliminary Result | Status |
|---|---|---|
| Distal assembly mass | 380.8 g | Estimated |
| Upper arm mass | 120 g | Estimated |
| Elbow torque at 50° | 0.417 N·m | Calculated from estimates |
| Elbow torque at 60° | 0.324 N·m | Calculated from estimates |
| Elbow torque at 70° | 0.222 N·m | Calculated from estimates |
| Target spring assistance | 70% | Design target |
| Spring force at 60° | 5.67 N | Preliminary |
| Elbow servo | MG996R | Selection pending validation |
| Base servo | RDS3115 | Selection pending validation |
| Elbow shaft | 8 mm candidate | Not finalized |
| Servo power rail | 6 V, approximately 6 A transient target | Preliminary |

## 11. Information Required to Finalize Calculations

The following information is still needed:

1. Actual smartphone mass and center of gravity.
2. Actual phone holder and wrist assembly mass.
3. Fusion 360 mass properties for the upper arm and upright.
4. Final elbow pivot and linkage geometry.
5. Spring anchor positions and spring length throughout motion.
6. Actual spring rate and preload.
7. Base and rotating assembly dimensions.
8. Bearing and shaft specifications.
9. Exact servo variants and manufacturer specifications.
10. Measured current consumption under operating loads.

## 12. Validation Status

All calculations in this document are preliminary.

Final engineering decisions must be based on the detailed CAD assembly, verified component specifications, appropriate structural analysis, and physical prototype testing.

No structural, electrical, or motion performance has yet been physically validated.
