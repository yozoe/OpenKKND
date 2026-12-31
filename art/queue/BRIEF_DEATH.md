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

- Unit `berserker`, number 1. Hit in the side while he runs or draws the bow: he spins half round with a wild swing of both arms, the knees cross, he falls over his own legs on the hip and rolls on the front and half back again. End: on the left side, half on the front, upper leg pulled up, one arm stretched far
above the head, the other bent before the chest, long torn garment thrown over the hips. The bow flies out of the hand and lies with the string up a step away; four or five arrows slide out of the quiver and lie like a fan at his shoulder. Marks: bald head with blue stripe, fur shoulder, quiver, pale bow.

- Unit `shotgunner`, number 5. Heavy and stubborn: hit in the chest, he takes it, head pressed down, rocks back and forth once, then the knees give way together, he drops on them, sits back on his heels with the gun as a crutch for an instant, and topples to the right like a sack. End: on his back and right side, belly up,
both knees bent to one side, left (strong) arm across the belly, right arm out. The gun falls along his legs. Marks: bald head, broad blue body, shell strap, long black gun, bare feet.

- Unit `pyromaniac`, number 3. Hit from the front: the heavy bottle on his back pulls him over backwards, he runs back two small steps on the spot, lands on the bottle, rolls over it to one side. End: lying obliquely on his right side, propped by the bottle, which lies on the ground behind his back, one leg straight, one bent, tunic spread,
one hand still at the hose. The lance falls across his shins, the hose stays joined at both ends and lies in a loop. Nothing explodes, no flame. Marks: grey bottle with brass wheel, hose loop, long lance, blue head band.

- Unit `rioter`, number 7. Light and thin: hit high, the feet leave the ground for an instant, he is turned in the air by a quarter and lands flat on shoulder and back, legs last. End: on his back, one arm under the back, the other flung out sideways, both legs drawn up and tipped over to one side, head bent back. The burning bottle falls, goes out and
lies beside the hand; the bottles at the belt lie on the ground at both hips. No fire. Marks: bare chest with light blue V braces, bottles, blue trousers.

- Unit `bazooka`, number 15. Hit from the left: the tube on the right shoulder pulls him to the right, he bends under it, knee and elbow strike the ground, then he lies down under his own weapon. End: face down, turned to the right, the long tube lies obliquely ACROSS his back and shoulder and touches the ground with both ends in a credible way, one
arm below it, the other stretched back along the body, one knee drawn up at the side; the scarf falls last over the head. Marks: long pale tube, scarf, blue back.

- Unit `crazy_harry`, number 17. A giant falls like a tree cut in steps: hit several times, he shakes, lowers the gun, takes it in his arms like a child, sinks on one knee, then on both, and falls forward and to the left with his full weight; the body bounces a little. End: on his belly, head on one side, the broad dark armour up, one arm
round the machine gun which lies beside him along the body, the other arm bent beside the head, legs apart by different amounts. Marks: broad dark shoulders with chains, blue back, long gun in the arm.

- Unit `vandal`, number 11. Tries to get away: hit in the back while he turns to flee, he throws up both arms, runs into the ground, slides nowhere, folds over the front knee and falls on chest and cheek. End: like a runner lying down: front leg bent sharply under him, rear leg straight, one arm stretched ahead, the other back beside the body with the palm up,
long white hair spread on the ground before him. Revolver lands ahead of the hand, the machete sticks nowhere but lies flat at his hip. The tins stay at the belt. Marks: white hair, grey vest, light blue trousers, pale blade.

- Unit `mekanik`, number 13, unarmed. Too tired to fight it: hit in the belly, he holds it with both hands, the hammer drops first, he bends, sits down slowly on the ground, looks down, then the upper body sinks over backwards and to the side. End: on his back, legs stretched out in front, crossed at the shins, both hands loosely on the belly, one elbow on the ground, head turned
away. The yellow helmet stays on his head and slips over the eyes. Hammer beside the knee, a wrench has fallen from the belt. Marks: yellow helmet, light blue waist cloth and knee rag, hammer.

- Unit `chieftan`, number 19. Shares his pictures with King Zog. He refuses to fall: hit, he bends, straightens up again, lifts the pistol once more half way, then one knee breaks, he props himself on the fist, the horned head sinks, and he falls slowly forward over this arm and rolls on the back. End: on his back, arms spread by different amounts, one leg straight, one knee
up and leaning outwards, hide spread under one shoulder. The helmet stays on; the horns lie on the ground, credible, head a little raised by them. Pistol one hand's breadth from the open hand. Marks: two pale horns, blue jerkin with round steel buckle, dark hide on one side, pistol.
