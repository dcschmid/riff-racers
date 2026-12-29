# Implemented gameplay

Iron Chorus has a five-driver grid, three-second countdown and three-lap race.
W accelerates, S brakes then reverses, A/D steers. The kart has immediate arcade yaw
and lateral grip with tunable speed limits, no wheel simulation.

Hold Space while steering above the minimum drift speed. Reduced grip keeps momentum
behind the nose. Charge reaches tiers at 0.65, 1.5 and 2.5 seconds by default.
Release Space to convert a reached tier to a timed boost. Merely tapping drift does
not grant boost. The HUD shows drift tier, speed, position, lap, race/lap/best time, Groove and short
callouts (see [hud.md](hud.md)).

Cyan chevron pads grant regular boosts on entry; repeated overlap cannot stack a
pad every frame. The orange stage ramp launches a kart and gravity returns it to
raycast ground. Grey shoulders reduce the maximum speed; outer barriers collide.
Karts separate and lose inward impact velocity when touching.

Complete every directional checkpoint in order before crossing the finish. Skipping
a gate or driving backward across it does not increment laps. A finish records a
fixed result/time. Four deterministic opponents use the same handling controller.
Backspace recovers at the last validated gate with velocity cleared. A prolonged
stuck state or falling below the world automatically recovers. R resets the entire
race; Enter starts, pauses or resumes.

F1 shows racing line, gate spans, gate recovery points, kart velocity and HUD
checkpoint/surface state. Q spends 60 Groove on 4.5 seconds of Amplify.
Groove rewards drift tiers/releases, ramp landings, both shortcuts and boost chains. The looping synthesized distorted riff,
148 BPM clock and HUD section changes demonstrate future music integration.

Gamepad uses triggers, stick, right shoulder, Start and D-pad controls. Keyboard is
verified through the input adapter and Linux runtime; physical gamepad testing remains.
Tune `game/core/kart/tuning.lua`; keep track/world differences in their content files.

The authored circuit is a 1.94 km, seven-section lap (a ring around the Main Stage, with the guitar bridge crossing over the canyon exit) (Festival Arena, Amp Canyon, Guitar Bridge,
Steelworks, Backstage, Speaker Jump, Main Stage Finale) with eighteen checkpoints. The five
Steelworks presses run on a readable eight-beat cycle with a lit telegraph, the Amp Canyon's boost
lanes alternate on the beat, the Speaker Jump offers a safe ramp and a risk ramp with a
perfect-landing strip, and three optional routes (the walled Foundry Lane, the open Backstage Bridge and the
Backstage Step with its small jump) save time only when driven cleanly. The HUD names each
section as you enter it. Groove rewards drifts, ramp landings, shortcuts and boost chains with
per-lap, per-source budgets. Recovery (Backspace) returns to the latest respawn point behind
you inside the current gate interval. See `worlds/iron-chorus.md` for exact numbers.
The finish presentation records total time, position and best lap.
