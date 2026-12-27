#pragma once

// Smoke and similar effects that the original does not have. They only change the picture. Call once in every frame, after
// the units and before the trees, the fog of war and the sidebar are drawn.
void hd_draw_effects();
