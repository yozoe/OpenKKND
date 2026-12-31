Approved drawing: `art/design/style-goal/wasteland/monster_truck.png`. Read `WASTELAND_EVOLVED_UNITS.md` first.

Small old pickup body on FOUR giant tyres. Tables 896 (idle, 16 x 1), 1024 (driving, 16 x 2). The roof gun is table 704 of the same MOBD, 16 directions, at present only in `bin/HD/pickup.hds`.

- Tyres nearly as high as the body, wide apart, deep treads as geometry, dusty grey-brown; axles, springs and shaft visible with air below the body.
- Short bonnet, small cab with wire mesh instead of glass, flat open bed with low walls, empty. Blue as given above, bonnet lit a little more, bed darker. One headlamp, pale bent pipe as bumper, wooden beam tied to one side of the bed.
- Gun: render table 704 anew as slim dark steel machine gun with thin barrel, box, short belt and simple post, as in the drawing, about 80 % of the present size, attachment and muzzle direction unchanged, no shadow, and put these 16 pictures into `monster_truck.hds` (do not touch `pickup.hds`).

### Second pass

Shape, tyres, tables and gun are right: keep them. Paint only: the blue is too bright and saturated, with cloudy light and dark patches like a watercolour. Calm sheet metal, blue as in `oil_tanker.hds` (rgb about 45 72 138), each plate one shade; bed floor darker with scraped bare steel in the middle; rust and worn steel along bonnet, roof edges, wheel arches and tailgate, large; dust on the lower body. Bumper dull steel.
