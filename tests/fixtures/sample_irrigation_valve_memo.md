# Invention Disclosure: Self-Cleaning Drip Irrigation Valve with Flow Feedback

*Fictional sample. The people, companies, contact details and test results below are invented.*

## Background

| Full Legal Name | Work Email | Phone | Home Address | Citizenship |
|---|---|---|---|---|
| Jordan A. Rivera | jordan.rivera@example-synthetic.test | 555-010-0142 | 123 Fictional Ave, Springfield, ST 00000 | United States |
| Priya S. Nair | priya.nair@example-synthetic.test | 555-010-0198 | 456 Placeholder Rd, Rivertown, ST 00000 | India |

Entity-status answers, recorded as given (reference figure: $262,380 gross income, https://www.uspto.gov/patents/laws/micro-entity-status):

- Any inventor's gross income above the reference figure: No
- Any inventor named on more than 4 previously filed applications: No
- Will be assigned to a business entity: Yes
- Company meets either of the above: No

## Disclosure & Timing

First successful trial: 2026-01-12 — On a workshop test bench, the prototype
closed to no measurable leak after 30 days of cycling on water with a hardness
of 300 mg/L as CaCO3.

Disclosures outside the company:

- 2026-02-05 — Fictional Valley Growers LLC. Showed the prototype to the farm
  manager and ran one cleaning cycle on a bench supply. Under NDA. Materials
  shared: demo video demo_2026_02_05.mp4 and a one-page spec sheet.

Uses outside the company:

- 2026-02-20 — Fictional Valley Growers LLC. The farm's crew ran two prototype
  valves unsupervised for one week on a 50 m drip line. Under NDA. Materials
  shared: field notes field_notes_2026_02_20.pdf.

## Problem Being Solved

Small solenoid valves on drip-irrigation lines stop closing fully after about
two weeks on hard water. Scale builds up on the valve seat, the diaphragm no
longer seats evenly, and each valve leaks about 0.3 L/h while it is supposed
to be shut, which overwaters the plants nearest the valve.

## What Exists Now

Standard normally-closed diaphragm valves press a bare rubber diaphragm
against a molded plastic seat, and scale bonds to both within weeks. Growers
either flush the lines with acid, which means shutting the system down, or
replace the valves each season. Timers that drive these valves do not know
whether a valve has actually closed.

## Associated Products / Technology Areas

- Drip irrigation
- Greenhouse automation
- Low-pressure fluid control
- Water metering

## How It Works

Fresh scale is brittle and bonds weakly to a fluoropolymer surface. Rapidly
lifting and dropping the diaphragm while a little water still flows cracks
that layer and rinses it away before it hardens, and a downstream flow reading
shows whether the seal is complete.

1. The controller energizes the solenoid, which lifts the pilot plunger and
   lets line pressure raise the diaphragm off the seat.
2. Water flows through the valve for the programmed watering time.
3. At the end of the cycle the controller pulses the solenoid 6 times at 5 Hz,
   so the diaphragm flutters against the seat and breaks off fresh scale.
4. The water passing during the pulses rinses the loosened scale downstream
   through a 1.5 mm flush groove.
5. The controller releases the solenoid and the diaphragm closes against the
   seat.
6. After a 10 s settling time the controller reads the flow sensor for 60 s.
7. If the flow is above 0.1 L/h, the controller repeats the cleaning pulses,
   up to 3 times, and then reports a fault.

## Components and How They Fit Together

- **Valve seat** — Gives the diaphragm a smooth, low-stick surface to close
  against. A 4 mm-wide stainless steel ring with a PTFE coating, pressed into
  the valve body, with a 1.5 mm flush groove around its outer edge.
  Parameters: seat width 4 mm; coating thickness 20-30 µm (range across the
  first batch of 12 seats). Relationships: pressed into the valve body; closed
  against by the diaphragm.
- **Diaphragm** — Opens and closes the water path, and strikes the seat during
  cleaning. A fabric-reinforced fluorosilicone disc, 28 mm in diameter and 1.2
  mm thick, clamped at its rim between the valve body and the bonnet.
  Parameters: diameter 28 mm; thickness 1.2 mm; lift during cleaning 0.4-0.6
  mm (full lift when watering is 2 mm). Relationships: closes against the
  valve seat; raised and released by pressure controlled by the pilot plunger.
- **Solenoid and pilot plunger** — Controls the pressure above the diaphragm
  so that a small coil can move it. A 9 V latching solenoid with a
  spring-loaded plunger that covers a 0.8 mm pilot port in the bonnet.
  Parameters: supply voltage 9 V; pulse energy 45 mJ (per open or close
  pulse). Relationships: vents the chamber above the diaphragm; driven by the
  controller board.
- **Flow sensor** — Shows whether the valve has really closed. A thermal flow
  sensor in a narrowed section of the outlet, 15 mm downstream of the seat.
  Parameters: lowest reliable reading 0.05 L/h; sampling interval 1 s.
  Relationships: mounted in the outlet of the valve body; read by the
  controller board.
- **Controller board** — Runs the watering schedule, the cleaning pulses and
  the leak check. A circuit board with a low-power microcontroller and a
  solenoid driver, in a sealed compartment above the bonnet. Parameters: leak
  threshold 0.1 L/h (averaged over 60 s). Relationships: drives the solenoid
  and pilot plunger; reads the flow sensor; powered by the battery.

## What Is Different — and Why It Matters

- Compared with the standard diaphragm valves described under What Exists Now:
  the valve cleans its seat mechanically at the end of every cycle, while the
  scale is fresh, instead of relying on acid flushing or replacement. On the
  same 300 mg/L bench supply, standard valves leaked about 0.3 L/h after two
  weeks, while the prototype showed no measurable leak after 30 days.
- Compared with irrigation timers that open and close a valve on a schedule:
  the controller measures flow after closing and cleans again if water is
  still passing. A valve that has not sealed is caught within about 70 s of
  closing, instead of when a grower notices wet soil.

## Key Features

- End-of-cycle flutter that breaks off scale before it hardens
- Flow check after every closing, with automatic repeat cleaning
- Flush groove that carries loosened scale away from the seat
- Latching solenoid, so the valve uses no power while it stays open or closed

## Prototype Challenges Overcome

- The first prototype ran one long cleaning pulse. It lifted the diaphragm but
  did not crack the scale. Short pulses at 5 Hz did, because the diaphragm
  strikes the seat each time.
- An EPDM diaphragm swelled after a few weeks with liquid fertilizer in the
  line and stopped sealing. Changing to fluorosilicone stopped the swelling.
- Without the flush groove, loosened flakes settled back on the seat and held
  the valve open. The groove gave them a path downstream.

## Materials, Parameters & Ranges

- Operating pressure: 50-200 kPa (range tested)
- Flow when open: 20-120 L/h (depends on the drip line)
- Cleaning pulse rate: 3-8 Hz (5 Hz worked best)
- Pulses per cleaning: 4-10 (6 used in the prototype)
- Water hardness tested: 150-300 mg/L as CaCO3
- Battery life: about 8 months (estimated from pulse energy at two cycles a
  day, not measured)

## Alternative Embodiments

- A motor-driven cam that flutters the diaphragm, in place of solenoid pulses.
- A seat made entirely of solid PTFE or PFA instead of a coated steel ring.
- A pressure sensor on each side of the valve, in place of the flow sensor, to
  detect a leak from the pressure difference.
- One controller and flow sensor serving several valves on a shared manifold,
  checked one at a time.

## Drawings & References Provided

- Valve cross-section — CAD drawing — Section view showing the seat, flush
  groove, diaphragm, pilot port and plunger. (valve_section_v3.step)
- Control sequence — diagram — Timeline of the watering, cleaning, closing and
  leak-check steps. (control_sequence_v2.pdf)
- Seat comparison photo — photo — A standard valve seat with visible scale
  beside the prototype seat, both after 30 days on the bench.
  (seat_comparison_2026_01_12.jpg)

## Open Items for the Practitioner

- Diaphragm wear from the cleaning pulses has not been measured beyond 30
  days; the inventors expect a season but have no cycle count.
- Behavior above 300 mg/L water hardness is unknown.
- The inventors asked whether the February farm trial affects when they need
  to file. Recorded here for their patent professional.
