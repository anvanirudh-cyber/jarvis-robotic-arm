# JARVIS Robotic Arm — Mechanical Design

## 1. Overview

The JARVIS Robotic Arm is a desk-mounted, two-axis robotic phone holder.

The mechanical design uses:
- A rotating base for horizontal movement (yaw).
- A fixed upright structure supporting the upper arm.
- A powered elbow joint for vertical movement (pitch).
- A manually adjustable friction hinge for smartphone tilt.
- An adjustable extension spring to counterbalance the upper arm.

The design prioritizes structural stability, low cost, ease of manufacturing, and maintainability.

## 2. Mechanical Architecture

The assembly is divided into the following subsystems:

1. Base and rotation mechanism
2. Fixed upright support
3. Upper arm and elbow joint
4. Servo-driven elbow linkage
5. Spring counterbalance mechanism
6. Wrist and smartphone holder

## 3. Base and Rotation Mechanism

### Purpose

Support the complete robotic arm while allowing horizontal rotation.

### Initial Design

- Target rotation: 180 degrees total.
- Use a bearing-supported rotating platform.
- Use the RDS3115 servo to drive the rotation mechanism.
- Use a gear or equivalent mechanical transmission between the servo and rotating platform.
- The bearing assembly must carry the structural load independently of the servo output shaft.
- The base should be secured to a desk.

### Design Considerations

- Bearing selection and mounting arrangement.
- Gear ratio and available servo travel.
- Mechanical rotation stops.
- Cable routing and prevention of wire twisting.
- Base footprint and resistance to tipping.
- Clearance between the rotating assembly and stationary structure.

### Pending Decisions

- Bearing type and dimensions.
- Turntable diameter.
- Gear geometry and ratio.
- Base dimensions and fastening method.
- Final yaw travel and servo configuration.

## 4. Fixed Upright Support

### Purpose

Connect the rotating base to the elbow pivot and provide structural support.

### Initial Design

- Target height from the base yaw plane to the elbow pivot: 200 mm.
- Primarily 3D-printed construction.
- Metal reinforcement where required.
- Support the elbow pivot on both sides wherever practical.

### Design Considerations

- Resistance to bending and vibration.
- Stiffness under the weight of the arm and smartphone.
- Secure attachment to the rotating platform.
- Clearance for the servo, linkage, and spring.
- Adequate wall thickness and suitable print orientation.

## 5. Upper Arm and Elbow Joint

### Purpose

Provide vertical positioning of the smartphone.

### Initial Design

- Pivot-to-pivot upper arm length: 150 mm.
- Operating range: 50–70 degrees from horizontal.
- Powered using an MG996R servo.
- Use a metal shaft with suitable bearings or bushings at the elbow pivot.
- Avoid relying on the servo output shaft to support the structural arm load.

### Design Considerations

- Upper arm cross-section and stiffness.
- Pivot shaft diameter and support arrangement.
- Bearing spacing and mounting.
- Servo mounting and accessibility.
- Mechanical travel stops.
- Collision clearance throughout the operating range.

### Preliminary Shaft Concept

An 8 mm metal shaft was considered as an initial design candidate.

This is not a finalized specification. Shaft diameter and bearing arrangement must be validated against actual geometry, loading, and deflection calculations.

## 6. Elbow Servo Linkage

### Purpose

Transfer torque from the MG996R servo to the upper arm.

### Preliminary Concept

Use a pushrod linkage connecting the servo horn to a crank attached to the upper arm.

Initial geometry for CAD exploration:

| Parameter | Preliminary Range |
|---|---|
| Servo horn radius | 10–12 mm |
| Arm-side crank radius | 25–35 mm |
| Pushrod length | 70–100 mm |

### Design Considerations

- Avoid dead-center linkage positions.
- Maintain sufficient mechanical advantage throughout the operating range.
- Prevent pushrod interference with the upright and arm.
- Provide secure pivot connections.
- Account for changing linkage angles during movement.
- Ensure the servo is not continuously exposed to stall conditions.

These dimensions are starting points for CAD exploration, not final manufacturing dimensions.

## 7. Spring Counterbalance

### Purpose

Reduce the gravitational torque experienced by the elbow servo.

### Initial Design

Use an adjustable extension spring connected between the upright structure and the upper arm or its linkage.

The spring should provide approximately 70% gravitational torque assistance as an initial engineering target.

### Design Considerations

- Spring rate and preload.
- Spring attachment locations.
- Perpendicular moment arm throughout the arm's travel.
- Spring extension and maximum allowable load.
- Secure spring retention.
- Clearance from moving components.
- Adjustability for future changes in arm mass.

### Important

Spring selection cannot be finalized using nominal force alone.

The spring geometry, attachment points, actual arm center of gravity, and force variation throughout the operating range must be evaluated in CAD.

## 8. Wrist and Smartphone Holder

### Purpose

Secure the smartphone and allow manual adjustment of its orientation.

### Initial Design

- No powered wrist servo.
- Use a manually adjustable friction hinge.
- Magnetic phone mount with an estimated mass of 69.8 g, based on the measured value provided.
- Include a secure mechanical attachment between the wrist assembly and upper arm.

### Design Considerations

- Phone retention and release.
- Friction hinge holding torque.
- Phone center of gravity.
- Mounting interface strength.
- Cable clearance, if charging is added later.
- Prevention of accidental phone release.

## 9. Materials and Manufacturing

### Primary Structure

- FDM 3D-printed PLA components for initial prototypes.
- Metal shafts at structural pivots.
- Bearings or bushings at rotating joints.
- Standard metal fasteners for structural connections.

### Manufacturing Constraints

- Available printer build volume: 256 × 256 × 256 mm.
- Design components to fit within the available build volume.
- Split larger components into mechanically joined sections where necessary.
- Use appropriate wall thickness, infill, and print orientation.
- Provide access for assembly and maintenance.

Final material selection should account for operating temperature, creep, fatigue, and expected service life.

## 10. Safety and Mechanical Protection

The design must include:

- Physical travel stops for yaw and elbow movement.
- Protection around accessible pinch points.
- Secure mounting of the complete assembly to the desk.
- Mechanical retention of the smartphone.
- Adequate clearance between moving components.
- A design that does not depend on servo stall torque to hold structural loads.

## 11. CAD Design and Validation Plan

The mechanical design will be developed in Fusion 360.

The CAD model should be used to evaluate:

1. Overall dimensions and component clearances.
2. Joint positions and motion ranges.
3. Base rotation and interference.
4. Linkage geometry throughout elbow movement.
5. Spring attachment geometry and moment arm.
6. Component mass and center of gravity.
7. Structural loading and potential deflection.
8. Assembly accessibility and manufacturing feasibility.

Fusion 360 mass properties should be used to refine the preliminary torque and spring calculations.

CAD workflow and the dimensions currently reported in Fusion are tracked in [CAD status](cad-status.md). Each part is intended to have its own Fusion file, with subsystem assemblies created before integration into a master assembly. Dimensions there are preliminary unless identified as user-confirmed.

## 12. Current Design Status

| Subsystem | Status |
|---|---|
| Overall architecture | Initial concept established |
| Base yaw mechanism | Concept established |
| Upright support | Preliminary dimensions established |
| Upper arm | Preliminary dimensions established |
| Elbow linkage | Initial geometry proposed |
| Spring counterbalance | Concept established; calculations pending |
| Wrist and phone holder | Concept established |
| Bearings and shafts | Selection pending |
| Individual CAD parts | In progress; see [CAD status](cad-status.md) |
| Subsystem and master assemblies | Pending |
| CAD mass properties | Pending |
| Physical prototype | Not started |

All dimensions and component choices in this document are preliminary unless explicitly identified as measured values. The design is not yet physically validated.
