# Mechanics and radome

## Rotating head

Use a continuous azimuth bearing and drive with a calibrated encoder and a
home reference. Balance the LimeSDR, RF converter, PA heatsink and antenna
around the axis. Choose motor and gear ratios only after calculating gravity,
wind, acceleration, friction and starting torque. The elevation axis needs
its own encoder, end limits, cable travel and a safe parked position. A
slotted marine antenna may provide a fan beam, but an elevation-resolving
scan needs an appropriate beam and tilt mechanism.

The preferred fixed-Pi variant requires a **USB 3-rated, continuously rotating
joint** and separately rated power circuits. A magnetic swivel USB connector
is not assumed suitable. Verify sustained bidirectional SDR streaming,
rotational lifetime, contact resistance, EMI, data integrity, grounding,
power current and peak voltage drop through the actual assembly. USB-C is a
joint/cable interface; the Mini itself has a USB-A plug.

Fallback: rotate the Pi with the SDR, use a short USB connection and carry
Ethernet/PoE or Ethernet plus separately protected DC through a compatible
joint. An oscillating cable loop is a simpler non-continuous alternative.
The full RF assembly rotates, so an RF rotary joint is not necessary.

## Radome

Choose a stationary radome large enough for the full elevation envelope,
service clearances and cooling. Candidate materials include UV-stable
polycarbonate or a purpose-designed microwave radome. Thickness, laminate,
curvature, seams, fasteners, surface coatings and **wet** conditions all
affect insertion loss and reflections; no generic thickness or waterproof
rating is assumed.

Specify and test an IP-rated enclosure system as a whole: flange and cable
glands, rated connectors, a suitable pressure vent, condensation management,
drainage, mounting interfaces, seals and a maintainable service procedure.
A drain may compromise an IP rating. Cooling and any heater require explicit
power and temperature budgets. Measure dry/wet radome loss, beam distortion
and TX/RX coupling at the selected frequency.

## Site

The prior Furuno installation demonstrates relevant experience, not that any
particular existing pedestal, waveguide or antenna is compatible at 10 GHz.
Assess the actual tower and hardware, RF coexistence, fall protection,
working clearances, structural and wind/ice loading, vibration, lightning
protection, bonding and access with the site owner and qualified personnel.
Do not infer safety or approval from a generic mast-height estimate.
