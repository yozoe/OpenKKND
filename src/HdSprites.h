#pragma once

#include <string>
#include <vector>

struct DrawHandlerData_Units;
struct MapdScrlImage;
struct Palette;
struct MobdSprtImage;
struct RenderString;
struct Sprite;

// High resolution true colour replacements for original sprites.
//
// The game keeps drawing into its 8 bit surface. Replacements are collected in a list for the
// graphics card, which draws them below the surface. Where one is drawn, what the surface has
// there goes into the list before it, and that part of the surface is marked with a colour index
// almost no image uses; everything drawn later overwrites the marks and so stays in front.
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

// Page 0 of the gallery lists the titles of the others: where the title of a page is, on the 640 x 480 screen.
bool hd_gallery_title(int page, int *x, int *y, int *width, int *height);

// Puts a page of HD/gallery.hdg on the screen of the multiplayer menu, which the gallery uses. Returns the number of
// pages, 0 if there is no gallery. Any number is a valid page, they repeat.
int hd_show_gallery(int page);

// Shows a map of Kaos Mode, by its place in the list, on the screen of that menu. Does nothing without HD/map_previews.hdg.
void hd_show_map_preview(int map);

// Draws a soft cloud over everything drawn so far: its middle and radius in original pixels, one of several shapes, its
// colour, and how much it hides (0 to 1).
void hd_draw_puff(float x, float y, float radius, int shape, unsigned int rgb, float strength);

// Adds light: a soft round spot, brightest in the middle.
void hd_draw_glow(float x, float y, float radius, unsigned int rgb, float strength);

// Draws an empty cartridge, length original pixels long, turned by angle (0 to 1 is a full turn); a rgb of 0 makes a shadow of it.
void hd_draw_casing(float x, float y, float length, float angle, unsigned int rgb, float strength);

// The jet of a flamethrower: one of HD_JET_FRAMES pictures from HD/flame_jet.hds, drawn from the nozzle at x, y. It is length long and
// width high, turned by angle (radians, clockwise from the right), and begins at the part `from` (0 to 1), where the fire has left the nozzle.
static const int HD_JET_FRAMES = 24;
bool hd_has_jet();
void hd_draw_jet(float x, float y, float length, float width, float angle, int frame, float from, float strength);

// Draws a picture of the game larger or smaller (scale), mirrored if wanted, without the limits of the original for sprites. x and y are
// where the point of the sprite is that its offset belongs to. Does nothing if the picture has no replacement. Not inside a script.
struct DataMobdItem_stru0;
void hd_draw_picture(const DataMobdItem_stru0 *item, float x, float y, float scale, bool mirrored, float strength);

// False if there is no HD art: then nothing may be added to the original picture.
bool hd_is_enabled();
bool hd_is_dimmed();

// Shows units, ground and effects as in the original, to compare them. Texts and menus stay as they are.
void hd_show_original(bool original);

// The picture of an oil deposit by what is left in it, null to show the original. x and y are its place on the map in pixels;
// under a drill rig the oil shows beside it.
MobdSprtImage *hd_oil_image(int x, int y, int oil_left, bool has_rig, const MobdSprtImage *original);

// A soldier dies: his sprite gets pictures of his own instead of the ones all soldiers of a side share. direction is 0 to 7.
void hd_begin_death(const Sprite *sprite, int unit, int direction);

// The picture of a dying soldier, null to show the original. Unlike the originals it is placed relative to the sprite, without an offset,
// but HD_DEATH_LIFT higher: the game leaves out pictures that begin below the screen, and a soldier reaches up from his feet.
static const int HD_DEATH_LIFT = 64;    // in original pixels, LIFT in art/prototype/death_pack.py
MobdSprtImage *hd_death_image(const Sprite *sprite, const MobdSprtImage *original);

// Draws the ground, before the surface.
void hd_draw_ground();

// True if this pixel of the surface is only a mark and something else has to show there.
bool hd_is_replaced(int offset);

// Draws the replacements, after the ground and before the surface.
void hd_end_frame();

// The palette is halved while the in-game menu is open; replacements follow.
void hd_set_dimmed(bool dimmed);

// The new main menu has wider buttons: makes all of them react to the mouse. Call when it is loaded.
void hd_prepare_main_menu();

// A picture that replaces a whole text in the menus, null if there is none. letter is any picture of its font.
MobdSprtImage *hd_text_image(const char *text, const MobdSprtImage *letter);

// The picture of a gun that belongs to this unit alone, null if there is none: some units borrow the gun of another one.
MobdSprtImage *hd_gun_image(int unit, const MobdSprtImage *original);

// The lines (UTF-8) of a text in Chinese from HD/briefings.txt, null to show the original.
const std::vector<std::string> *hd_translation(const std::string &key);

// Writes a line in Chinese into a row of a string, x and y are its top left corner; the rest of the row becomes empty.
// Shows at most limit characters.
void hd_write_line(RenderString *string, int row, int x, int y, const std::string &text, int limit = 1000);
static const int HD_LINE_HEIGHT = 16;

// A word, a message or a format for sprintf in Chinese, the original if there is no translation. A price may follow.
const char *hd_word(const char *english);

// A frame with one line of text in Chinese, null if hd_word() has none: then show the original. x is the middle of the
// frame, or its right edge.
RenderString *hd_text_box(const char *text, int x, int y, bool right, int z_index);
