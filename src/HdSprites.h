#pragma once

struct DrawHandlerData_Units;
struct MapdScrlImage;
struct Palette;
struct MobdSprtImage;

// High resolution true colour replacements for original sprites.
//
// The game keeps drawing into its 8 bit surface. Where a replacement is drawn, that part of
// the surface moves to a larger true colour frame and is marked with a colour index almost no
// image uses; everything drawn later overwrites the marks and so stays in front.
//
// A replaced map is marked the same way, but the renderer draws it straight from textures below
// the surface.

void hd_begin_frame(unsigned char *surface, int width, int height);

// Draws the replacement of a sprite, false if there is none. x, y and the clip rectangle are
// in original pixels, x and y relative to the clip rectangle.
bool hd_draw_sprite(
    const DrawHandlerData_Units *sprite, bool mirrored, const unsigned char *team_palette,
    int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
);

// Draws a replaced layer of the level map, false if there is none. Trees, bridges and other things
// of the upper layer are painted on the ground too, and only drawn again over what is behind them.
bool hd_draw_map(
    MapdScrlImage *layer, int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
);

// Draws the ground, before the surface.
void hd_draw_ground();

// True if this pixel of the surface is only a mark and something else has to show there.
bool hd_is_replaced(int offset);

// Puts the high resolution parts on top of the frame that has just been drawn.
void hd_end_frame();

// The palette is halved while the in-game menu is open; replacements follow.
void hd_set_dimmed(bool dimmed);

// The new main menu has wider buttons: makes all of them react to the mouse. Call when it is loaded.
void hd_prepare_main_menu();

// A picture that replaces a whole text in the menus, null if there is none. letter is any picture of its font.
MobdSprtImage *hd_text_image(const char *text, const MobdSprtImage *letter);
