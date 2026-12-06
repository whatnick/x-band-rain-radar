# PoE and motor interface

Planned fixed-side Pi-compatible power and control board: negotiated 802.3bt
PD interface, isolated conversion, separately protected Pi/head/motor power,
azimuth/elevation motor drivers, encoder and home/limit inputs, telemetry and
an independent fail-safe PA interlock.

The actual Pi model, HAT mechanical interface, motor type, supply rails,
power classification, protection and rotary-joint pinout are not yet chosen.
A separate supply architecture may be necessary if measured load exceeds
the negotiated PoE budget.

Start with the [azimuth/elevation controller design brief](design-brief.md)
for printer-hardware and closed-loop feedback candidates, axis interfaces,
power partitioning and bench-validation gates. No motor or driver is selected.
