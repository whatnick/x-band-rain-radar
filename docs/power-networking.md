# Power and networking

## Baseline topology

```text
5G modem LAN -> IEEE 802.3bt Type 4 injector -> outdoor Ethernet
 -> rated protection / entry -> PD and isolated DC conversion -> Pi + motors
 -> protected power slip rings -> rotating SDR + converter + PA
```

The Pi's Wi-Fi and Bluetooth can be disabled; Ethernet remains connected to
the 5G router. The injector requires its own compatible supply. A 5G modem
does not itself imply PoE output or provide RF/transmitter authorisation.
Use authenticated remote access, local raw-data storage, and a planned way to
disable transmission if connectivity or control is lost.

Type 4 can provide up to 90 W at the PSE and 71.3 W at the PD under the
standard's specified channel and negotiation conditions. This is **PD input**,
not usable load power. DC conversion, connectors, slip-ring resistance,
protection and operating temperature consume margin; the system must honour
the power actually negotiated, including demotion. Confirm the selected
injector, PD, cable, surge protection and rotary joint as one channel.

An illustrative budget only, requiring measurement:

| Load | Estimated average |
|---|---:|
| Pi and local storage | 8-15 W |
| LimeSDR and converter | 5-10 W |
| RF PA and driver | 5-20 W |
| Motors, control and cooling | 7-25 W |
| Total before converter losses | 25-70 W |

The upper end does **not** fit within a 71.3 W PD budget after conversion
losses. Measure simultaneous peak and average consumption; derate for startup,
motor stalls, thermal limits, PoE class and cable length. Design fail-safe
load shedding and limit stored-energy inrush. Do not rely on a Pi GPIO or USB
port to power the PA or motors.

## Cable and tower

The typical copper Ethernet channel limit is 100 m total, including the
horizontal run, vertical run and patch leads; a rotary joint and surge
protectors add electrical impairment and are not represented by a reliable
generic cable-equivalent distance. Certify the complete link under rotation.
The actual mast height is limited by the complete route and the site design,
not a universal height number.

Use appropriately rated outdoor cable, connectors and glands, drip loops,
compatible Ethernet/PoE surge protection and an engineered site bonding and
lightning system. IP ratings apply to the complete mated assemblies.
If the link budget or power budget fails, consider a suitably rated and
powered network hop, or fibre data with separately engineered DC power.
Do not assume PoE power is preserved through an extender.
