You design the effects that show that a building is under construction in the HD version of the 1997 strategy game KKnD Xtreme.
Use your built-in image generation tool. Look first at these files of the finished HD art, and use them as references:
- `../machine_shop/gameview.png` (if it exists) and `../machine_shop/original.png`: the construction stages of a building of the Survivors
- `../blacksmith/gameview.png` (if it exists) and `../blacksmith/original.png`: the same for the Evolved
- `../outpost/gameview.png`, `../clanhall/gameview.png`: style of the finished buildings

The camera is fixed: isometric, from above at about 50 degrees, light from the upper left. During construction the game shows 3 still
pictures one after the other, each one more complete. The effects are laid over them and must not hide the building.

Draw two pictures, one for each side, same style and light as the finished buildings, plain light grey background, no text:

1. `survivors.png`: the half finished machine shop with yellow-black steel scaffolding tubes around its open side, a small tower crane arm
   with a hook, two bright blue-white welding flashes with orange sparks falling down, dust clouds at the base, two flashing amber
   warning lights, a stack of steel beams and a cement bag in front. Military and industrial.
2. `evolved.png`: the half finished blacksmith's shop with a crooked scaffold of tree trunks, bones and rope, a rope hoist lifting a
   stone, two torches with fire and dark smoke, hammer sparks at a stone, dust at the base, piles of bones, hides and rocks. Primitive and wild.

Show below the building in each picture, small, in one row: the single animated parts on their own: 3 phases of the flash or torch,
3 phases of the sparks, 3 phases of the dust, the light or hoist.

3. `sequence.png`: one row for each side with 4 steps from left to right: foundation with much dust; walls with scaffold and welding or
   hammer sparks; almost finished, scaffold smaller; finished building with a ring of dust blown outwards, scaffold gone.

Save each prompt next to its picture as `<name>.txt`. Never overwrite a picture: rename a rejected one to `<name>-v1.png` and so on.
View every result; repeat it if the camera direction, the design of the building or the side is wrong. Write only in the current directory.
Finish with three lines about what could be hard to recognise at game size (a building is about 500 pixels wide there).
