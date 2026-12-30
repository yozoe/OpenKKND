### Reason for this revision: the Survivors look too clean

The user rejected the SHAPE of the present design, not only its colours: it looks like a modern special forces unit or a toy. The new design is approved:
`art/design/style-goal/wasteland/<unit>.png` (large view, front and rear view from above). Where this note contradicts the general revision above ("keep silhouette",
"a new drawing only where asked", the old notes per unit), this note wins.

The Survivors lived in bunkers for 60 years and use only salvaged, mismatched, often repaired things. In the model:

1. Rebuild the body and equipment as real GEOMETRY after the approved drawing: asymmetric, torn hems, bent plates, bags, tanks and tarpaulins that change the outline.
   Repainting the old clean model is not enough. A viewer who sees drawing and sprite side by side must find every large feature of the drawing in the sprite.
2. Project the colours of a drawing onto the model where possible, so that patches, folds, rust and grime come from the drawing. For this make a new `turnaround.png` (infantry) or
   `sheet.png` (vehicles) from the approved picture. Rename the present `gameview.png`, `turnaround.png` or `sheet.png` and their prompts to the next free `-v<n>` first, then copy the
   approved picture to `gameview.png`. Never overwrite a drawing.
3. Colour: worn cobalt blue, neither the light sky blue of the present sprites nor nearly black. Blue is the team colour: it covers at least 40 % of the unit, the mask covers it, and at real
   game size blue has to be seen at once in every direction. Do not brighten with a high `vivid`; skin stays natural and dirty, not orange. Rust, steel, leather and canvas stay out of the mask.
4. Large shapes first. An infantryman is about 100 HD pixels high: exaggerate the big features (pack, hood, apron, shoulder plate) a little, leave out what is smaller than 3 pixels.
5. Unchanged: tables, directions, frames, poses, scale, origin, ground contact, attachment points, and the area on the ground. The outline may grow by at most 10 % of the height.
6. No bones, horns, fur or spikes: those belong to the Evolved.

Before the full render compare four directions with the approved drawing, enlarged and at game size, and improve at least twice. Save this comparison as `wasteland.jpg` in the folder of
the unit: approved drawing at the left, 4 directions of the finished pack enlarged 4 times at the right, and below them the old and the new sprites at game size on sand.

### Seen at once on every ground

The user stressed this: a unit must not vanish in the scene. Rust, leather and canvas have the colour of sand, dark blue disappears on dark earth and in shadow.

- Check the sprites at game size on pieces of the real maps with `art/prototype/ground_check.py`, old pack in the first row, new one in the second: light sand, red-brown earth, green grass, dark or paved ground. Not only on plain sand.
- Blue is lighter and clearer on the surfaces that are seen from above (hood, shoulders, back, turret roof, front deck); dark creases and dirt lie at the sides and near the ground.
- A thin dark edge where body meets ground, and lighter upper edges, separate the unit from its surroundings. No outline all round.
- Brown and canvas parts are darker or lighter than sand, never equal to it, and never form the outline on a whole side.
- Beside the old sprite the new one must be found just as fast. If not, lighten the blue before anything else.

### Colour and relief in numbers

Measure the team colour with `<Blender's python> art/queue/blue.py bin/HD/<unit>.hds`. The approved drawings have about rgb 50 54 83, brightness 29 63 94, grain 11.4 at game size: a little too dark for
the game. Smooth bright blue (rgb 63 99 183, grain 6.8) looks like a plastic raincoat and was rejected. Targets: rgb about 45 72 138 (each within 12), brightness at 10 / 50 / 90 % about 32 / 78 / 125,
grain about 9 to 12 for cloth, 5.5 to 8 for painted plates. The grain has to come from folds, seams, stains and chips of 2 to 6 HD pixels fixed on
the model; not from random noise and not from sharpening the picture. The numbers only warn of plastic, they are no aim: a tank that reached 10.4 with dark veins all over its paint looked like camouflage and was
rejected. Large plates stay calm, wear sits at edges, bolts and where people climb. Parts that are not blue in the drawing (wheels, cans, boots) are not painted blue to raise the share of the team colour.
- Large plates of a building need this too: a tower with grain 2.8 was rejected as plastic; aim at 5.5 to 8.
- Turrets: compare the side view with the sheet. The gun leaves the turret where the sheet shows it, normally the middle of its front, and never rises above the roof.
