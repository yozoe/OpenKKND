# Death animation of one soldier

OpenKKND, the HD art of a real-time strategy game of 1997. Until now all soldiers of a side shared one death of 6 pictures in which everybody turned into the same light blue figure. The user finds the poses of the
original ugly and wants new ones, for every soldier in his own finished look. Do not copy the original poses.

## What to make

`art/prototype/units/<unit>_death.py`, which builds the finished model of `art/prototype/units/<unit>.py` (same geometry, colours, materials, light, scale, camera, shadow and same values for `load()`), renders it
dying and writes `bin/HD/<unit>_death.hds` with `save()` of `art/prototype/death_pack.py`: 8 directions x 12 pictures. Read that file first. Steps: `preview` (directions 1, 3, 5, 7), `render`, `pack`, `check`.
Reuse the code of the unit by importing it; if the import runs a step, put that part behind `if __name__ == '__main__'` without changing anything else. Do not change the look or the pack of the living soldier.
Blender only with `python3 <repository>/art/queue/blender.py -b -P <script> -- <step>`. Work only in the folders you may write to. Do not touch src/, mac/, other units or git.

## Movement

- Picture 0 is almost the standing pose of that direction (idle table), so that nothing jumps when the soldier is hit. The soldier keeps his direction: the fall is one movement in 3D, seen from 8 sides, never 8 different ones.
- 12 pictures of 1/20 second: 0 to 1 the hit (upper body jerks, head follows later), 2 to 4 the knees give way, weight tips over, 5 to 7 the fall, faster and faster, 8 hits the ground with a small bounce, 9 to 10
  arms and head settle, 11 lies still. Timing by gravity, no even steps, no sliding: the feet stay where they are until they lose the ground.
- A body with weight and joints: hips, waist, neck, shoulders, elbows and knees bend on their own and within what a human can do. Not a stiff figure that tips over like a board, no limb through the body or the ground,
  no floating. In the end every part lies ON the ground, the body flat, about as long on the screen as the soldier was high, the middle within 8 original pixels of the place he stood on.
- The two sides differ: one knee drawn up, one arm flung out, the head turned to one side. Relaxed, not a star with four spread limbs and not standing at attention.
- Cloth, bags, hood and coat tail follow and lie on the ground. The weapon leaves the hands in pictures 3 to 5, falls by itself, turns, and lies beside him; it neither vanishes nor changes its size.
- `save()` stores y with `LIFT` added; a `check` that reads the pack of the death again takes it off.
- No blood, no wounds, no torn off parts: the engine adds its own drops. The shadow follows the body and becomes narrow and close when he lies.
- Seen at game size, the last picture must be readable at once as this very soldier lying on the ground: his large marks (named below) stay visible.

## Check

Show all 96 pictures enlarged 3 times in `art/design/<unit>/death.jpg` (a row per direction) and look at them, also as a sequence. Improve the poses at least twice before the full render: compare with how a person really
falls, look for stiff boards, broken joints, floating or sunken parts, cut off edges, jumps between two pictures and between picture 0 and the idle sprite in `bin/HD/<unit>.hds`. The team colour mask has to follow the blue parts.
Report in Chinese in at most 12 lines, with what is still weak. Last line `RESULT: OK` only if the pack is written and was looked at, else `RESULT: FAILED` and the reason.

## Your soldier

Named per unit. Used so far:

- Unit `swat`, number 4. Hit in the chest from the front: thrown back half a step, the head falls back, the rifle slips out of his hands to his left; the knees give way, he sits down hard, falls over backwards on his blanket
roll and rolls a little onto the right side. End: on his back, turned a little to the side, left knee drawn up, right arm flung out, face to one side. Marks: blue helmet with dark visor, large blue door plate,
black tyre on the other shoulder, blanket roll under him, torn tail spread on the ground, long rifle beside him.

- Unit `flamer`, number 2. Hit from behind: arches forward, drops on both knees with a jolt, stays upright for an instant, then falls forward and to the left, catching himself weakly with one arm. End: face down, turned a little to
the side, the two tanks (red and blue) on the back pointing up and clearly visible, hood over the ground, one arm under the body, the other stretched forward, coat spread to one side, one leg bent. Lance with its hose in front of or
beside him, hose still joined to the tank and not stretched. Marks: hood, red and blue tank, ragged coat, lance.

- Unit `technician`, number 12, unarmed. Hit from the side: spins about a third of a turn, grabs his side, one leg folds under him, he goes down over the hip and elbow and rolls onto the side. End: on his side,
a little curled up, both knees bent by different amounts, one arm in front of the face, the other on his hip. The yellow hard hat comes off in the fall, rolls a little and lies beside the head (grey hair becomes visible);
wrench and coil stay on him. Marks: yellow hat, black coil, steel arm, wrench, bandaged shin.

- Unit `rifleman`, number 0. The script of the living soldier is `art/prototype/units/rifleman_unit.py`. Hit in the shoulder while he stands with the rifle: the right shoulder is torn back, he turns about a quarter, stumbles one step, the knees bend, he drops onto the left knee and then falls on his side and back over the sleeping roll,
which keeps his shoulders off the ground. End: half on his back, half on the left side, leaning on the roll, head hanging back over it, right arm across the belly, left (quilted) arm stretched beside him, one leg straight, the other bent outwards. Rifle first slides along his body, ends across his shins or beside the hip.
Marks: blue headscarf, large sleeping roll under him, bare arm and blue sleeve, long rifle, tyre knee pad.

- Unit `sapper`, number 6. Hit in the belly: he folds in the middle, both arms close round the body, staggers, sinks on his knees and tips slowly forward and to the right onto shoulder and face, the drum on his back swings over and pulls him a little further. End: on his front and right side, knees drawn up under him, seat a little raised at first and then
sinking, the blue drum on his back tilted, two or three red sticks have rolled out and lie near it, gloved arm in front of the head, bare arm under the belly, apron spread between the knees. The sticks do not explode.
Marks: brown bald head with dark goggle strap, blue drum with red sticks, thick glove, apron strips.

- Unit `saboteur`, number 10. Hit while crouched: a jerk to the left, the legs slip away to one side as on ice, he lands on the hip, tries to hold himself on one hand, the elbow gives way and he sinks sideways onto his back equipment. End: sitting shape fallen over: on the left side, both legs stretched to the same side but crossed, upper body turned up,
one arm over the bag, the other flung above the head. The pot helmet slides off when the head strikes, rocks once and lies upside down beside the head (dark cropped hair, mask stays on). The pistol lands two hand widths away.
Marks: blue pot with handle, blue cylinder, rope ladder, bag, mask with hose.

- Unit `rpg_launcher`, number 14. Hit from behind on the left: he is pushed forward, takes two quick short steps without moving further than 5 original pixels, trips and falls at full length forward, hands in front, chest first, then the head. In this fall the strap breaks: the launcher slides off the back over the shoulder, bounces with one end and lies obliquely beside him.
End: flat on his front, one arm above the head, the other beside the hip with the palm up, one lower leg raised for a moment and then dropped, cape thrown over the back of the head and one shoulder. The two rockets stay at the hip.
Marks: long launcher with funnel beside him, cape, rusty shoulder shield, ear protectors, olive and red rocket.

- Unit `sniper`, number 16. Hit in the head or chest from far away, the silent death: no jerk back. He goes stiff for two pictures, the rifle sinks, then all joints give way at once and he sinks down straight in himself like a dropped cloak, knees to one side, sits on his heels, and the upper body leans slowly over sideways to the right. End: on the right side, legs folded,
the long cloak spread out round him like a fan and covering hips and one leg, one arm out from under it, the beret has fallen off and lies an arm's length from the head (short dark hair visible). The rifle, still upright at first, falls over last, away from him.
Marks: red beret, wide ragged cloak, very long rifle, scarf.

- Unit `general`, number 18. Shares his pictures with El Presidente. A proud, slow death: hit in the chest, he staggers back half a step, presses the left hand to his chest, holds himself upright for a moment with raised chin, the pistol arm drops; one knee gives way, he kneels on it, then falls over backwards and to the left at full length. End: on his back, chest up, left hand on the chest,
pistol arm stretched out to the side with the pistol just beyond the open hand, one leg straight, one bent under the other, the greatcoat open and spread out on both sides like wings, with its torn strips. The cap falls when he hits the ground and lies above his head with the flat top up (grey hair and moustache visible).
Marks: cap, grey hair, ochre sash, brass shoulder, spread coat.
