# JARVIS Arm — Fusion 360 CAD Status

This document records the current CAD workflow and part details reported in the Fusion 360 work session. It is not a release drawing. Dimensions are nominal and unverified unless marked user-confirmed.

## Workflow

1. Model each part in its own Fusion file.
2. Save parts in the Fusion project `JARVIS`, folder `JARVIS_ARM`.
3. Create subsystem assemblies after their parts are accepted.
4. Integrate subsystem assemblies into a master assembly.
5. User runs each Fusion script, reviews the part, and saves it. Debug from the reported Fusion error or screenshot before moving to the next step.

No physical testing has been performed or claimed. The chat did not provide CAD mass properties or material assignments, so no mass or center-of-gravity value below is CAD-derived.

## Parts and assembly state

| Part / assembly | Current record | Dimensions or interface | Remaining work |
|---|---|---|---|
| Base plate (`JARVIS_BasePlate`) | User reported saved and visually accepted | Circular plate Ø160 mm × 12 mm; center hole Ø8 mm; four Ø5 mm holes on a 60 mm square pattern (90° spacing) | Confirm actual saved model dimensions and desk fastener choice |
| Bearing race (`JARVIS_BearingRace`) | User reported saved | Concept ring Ø100 mm OD, Ø70 mm ID, 8 mm thick | Select actual bearing; design retention and mounting interface |
| Yaw deck (`JARVIS_YawDeck`) | User reported complete | Concept plate Ø120 mm, Ø70 mm center opening, 8 mm thick; four Ø4 mm holes on a 60 mm square pattern | Resolve attachment to the race: current race concept has no matching holes |
| Mast (`JARVIS_Mast`) | User-created Fusion part; screenshot shows it on the base | Pivot center target 200 mm above yaw plane; ear gap user-confirmed at 30 mm; pivot hole nominal Ø8 mm | Confirm saved file and exact geometry; user owns the recessed triangular styling, whose exact profiles are not specified here |
| Upper arm (`JARVIS_UpperArm`) | Scripted part; latest requested edits need user confirmation in Fusion | Pin-to-pin length 150 mm; Ø8 mm pin holes; proximal boss Ø32 mm; smaller distal boss Ø24 mm; proximal width 28 mm to fit the 30 mm ear gap; distal width 22 mm | Confirm both bosses merge into the beam and inspect clearances; keep beam plain for now |
| Base assembly | Not yet created | Should locate plate, bearing interface, yaw deck, and mast | Create after interfaces and individual part files are confirmed |
| Master assembly | Not yet created | Integrates completed subsystem assemblies | Create after subsystem assemblies and motor mounts are defined |

## Design decisions captured in chat

- Target base yaw is 180° total, supported by a bearing rather than the servo output shaft.
- The upright pivot center is 200 mm above the yaw plane; upper arm pin-to-pin length is 150 mm.
- Upper arm elbow actuation uses an MG996R linkage concept with adjustable spring counterbalance.
- Phone tilt is manual; no powered wrist axis was requested.
- Keep the model functional and plain while the user handles the mast's visual triangular recess design.
- Keep motor mounts in the design. Their dimensions and final geometry remain open; the yaw mount is for an RDS3115 concept, and the elbow uses an MG996R concept.

## Open items absent from the current CAD record

- Exact bearing type, dimensions, retention, and the race-to-deck fastener pattern.
- RDS3115 mount, yaw gear geometry, ratio, travel stops, and cable routing.
- MG996R mount, final pushrod pivots/length, and collision clearances.
- Spring anchors, free length, rate, preload, and force over the full arm range.
- Final wrist friction hinge, phone clamp, and phone retention details.
- Exact shaft, bearing/bushing, fastener, and purchased servo dimensions.
- Material assignments and Fusion mass/center-of-gravity exports for parts and assemblies.
- Refined torque, spring, shaft/bearing, yaw drive, and stability calculations from the completed CAD.
- Base and master assembly files.
- Physical prototype and validation results.

Update this table when the user confirms a saved part or provides exact hardware dimensions. Keep estimated values clearly separate from CAD-derived values.
