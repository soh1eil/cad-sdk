# Ready prompts

Copy one into a connected agent. Each example folder in [`../examples`](../examples) has its own prompt too.

## One part
```
Using the cad tools, make a flange 80 mm in diameter and 10 mm thick with a 30 mm centre hole and four M6
holes on a 60 mm circle. Make the sizes parameters and check the picture at the end.
```
```
Design a wall bracket for a 40 mm pipe clamp. It is 3D printed in PETG and fixed with two 5 mm wood screws.
Choose the sizes, list your assumptions, and show me the front and iso views.
```
```
Make a knob 40 mm across with eight finger grooves and a hexagon pocket for an M6 nut on the underside.
```

## A part with requirements
```
I need a NEMA 17 motor mount plate: 31 mm square hole pattern with M3 clearance holes, 22.5 mm centre boss
opening, mounted to a 2020 aluminium profile with two M5 screws. 5 mm thick aluminium. Ask me before you
assume anything that changes the geometry.
```
(Check motor and profile sizes against the data sheets of the parts you actually have.)

## A small assembly
```
Make a box for a circuit board of 80 x 50 mm with a lid. 2 mm walls, four M3 standoffs 5 mm high with a 3 mm
margin from the board edge, an opening for a USB-C cable on one short side. Box and lid must be two separate
bodies with 0.2 mm clearance. Report the body count and a section view through a standoff.
```

## A whole gearbox
```
Design a two-stage spur gear reducer of about 12:1 for a 12 V gear motor, to be 3D printed.
First write down the plan: ratios and tooth counts for both stages, module, centre distances, shaft and
bearing sizes, and how the housing splits. Wait for my OK.
A reply "running" is not an error: call wait_for_build instead of sending the change again.
Then build it one body at a time: gears, shafts, housing base, cover. Use gear features, set their
phases so they mesh, keep every part a separate body, keep 0.2 mm clearance, and after each part tell me the
body count and show a picture. Finally list what you assumed and what still needs checking, including strength.
```

## Gears, sheet metal, frames
```
Make a helical gear pair, module 2, 18 and 36 teeth, 20 degree helix, 12 mm wide, on parallel shafts, meshing.
Show me a top view where the teeth meet.
```
```
Make a 1.5 mm steel sheet bracket, 100 x 60 base with a 25 mm flange, show the problems list if any, and export
the DXF.
```
```
Make a welded frame 500 x 300 from 40 x 40 x 3 square tube.
```

## From a STEP file
```
Upload this STEP file, import it with mode "rebuild", tell me how much is editable, then add it to the model
and make the plate 2 mm thicker.
```
