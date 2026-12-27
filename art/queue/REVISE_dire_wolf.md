### Reason for this revision: six legs and a dwarf mutant

The drawing and the model show an ordinary wolf with FOUR legs and a tall, tanned human as rider. Both are wrong. The manual of the game
(`art/design/evolved/README.md`) describes a wolf with SIX legs ridden by a DWARF mutant with a gun, and `original.png` agrees: three
pairs of feet in the side view while standing (fourth row). This goes before anything above about keeping drawings, model and silhouette.

1. Rename `gameview.png`, `sheet.png` and their prompts to the next free `-vN` and draw both anew:
   - the wolf: three pairs of legs (front, middle, hind), each clearly separate in the side view, longer trunk to carry them, lean and
     scarred, low long head with bared teeth, bony spikes along the spine, long tail. Check the number of legs in every view of the
     drawing before going on, image generators like to make four or five; draw again until there are exactly six.
   - the rider: a short, broad, hunched dwarf mutant, large misshapen head, sickly grey-green to ochre blotched skin, one arm larger than the
     other, short legs that end at the saddle, hide, bone and scrap instead of a clean vest, a crude long gun. No copy of an actor's face.
     His height above the saddle stays that of the original sprite, so that he is not lost at game size: broad, not tiny.
   - blue as in the original: it is nearly all blue there, so fur along the back, tail and flanks, war paint and the rider's rags are
     blue; belly, legs, muzzle, skin, bone, leather and gun have natural colours. The team must be recognised at once.
2. Rebuild the MODEL: six legs with their own bones and joints. Walk and gallop: the third and fifth rows of `original.png` show the
   phases of the seven frames. Middle legs move half a phase apart from the front ones, or follow the original where it can be read; in the
   stretched frame all six are off the ground or reach out as there. No foot slides, sinks into the ground or passes through another leg.
3. Same tables, directions, frame counts, size and position on the ground as now, and the same place of the muzzle when firing.
4. Shadow no longer than in the original: the last report calls it too long. Use `short_shadows()` or the same method.
5. Pack and view `check.jpg`: idle, walk and attack beside the original, in side, diagonal, front and rear view. In the side view at game
   size three pairs of legs must be countable, and the rider must not look like a Survivor. If not, make the legs thicker, the gaps wider
   or the legs lighter than the shadow behind them.

Say in the report how many legs are visible in the side view and what the shadow measures against the original.
