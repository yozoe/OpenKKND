#include "src/HdSprites.h"

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <tuple>
#include <vector>

#include "src/kknd.h"
#include "src/Map.h"
#include "src/Render.h"
#include "src/_unsorted_data.h"
#include "src/Infrastructure/Renderer/Renderer.h"

using Infrastructure::DetailRect;
using Infrastructure::GroundChunk;

extern Palette *render_current_palette;
extern std::shared_ptr<Infrastructure::Renderer> gRenderer;

static const char *const pack_names[] = { "rifleman", "pickup", "dirtbike", "menu" };
static const char *const map_names[] = {
    "surv_01", "menu", "menu_multiplayer", "menu_new_game", "menu_load_missions", "menu_new_missions", "menu_kaos_mode"
};
static const int SCALE = 4;
static const int TILE = 32;
static const int CHUNK = 128;             // original pixels per side of a piece of the ground
static const unsigned char MARK = 241;    // the least used index in the original art
static const int TEAM_COLOR_INDEX = 10;   // middle of the 16 colour ramp units are recoloured with

struct HdSprite {
    int pack;
    int x, y, width, height;    // in HD pixels, relative to the original top left corner
    uint32_t offset;
    std::vector<unsigned char> pixels;    // BGRA premultiplied, then the team colour mask
};
struct HdPack {
    std::string path;
    uint32_t team_color;
};
struct PackSprite {
    uint32_t hash, original_width, original_height, mirrored;
    int32_t x, y, width, height;
    uint32_t offset;
};

typedef std::tuple<int, int, uint32_t, bool> SpriteKey;    // original width, height, hash, mirrored
static std::map<SpriteKey, HdSprite> sprites;
static std::vector<HdPack> packs;
static bool loaded = false, enabled = false, dimmed = false;

// The ground, one block of SCALE x SCALE pixels for every original pixel.
struct HdMap {
    std::string path;
    uint32_t lower, upper;                   // fingerprints of the original layers
    int width, height;                       // in tiles
    std::vector<unsigned char> blocks;       // two BGR colours, then 2 bits per pixel between them
    std::vector<uint16_t> cover_index;       // for every tile, 0 if there is nothing in front
    std::vector<unsigned char> cover;        // 4 bits per pixel, how much of it is in front
};
static const int BLOCK = 10, COVER = 8;      // bytes for one original pixel
static std::vector<HdMap> maps;
static int ground = -1;                      // the map in this frame
static std::vector<GroundChunk> chunks;

static unsigned char *surface;
static int surface_width, surface_height;
static std::vector<uint32_t> frame;          // the whole screen, SCALE times larger
static std::vector<unsigned char> moved;     // for marked pixels, where their content is
static const unsigned char IN_FRAME = 1, IN_GROUND = 2;
static std::vector<DetailRect> rects;

static void load_packs() {
    loaded = true;
    for (auto name : pack_names) {
        HdPack pack;
        pack.path = std::string(game_data_installation_dir) + "/HD/" + name + ".hds";
        FILE *file = fopen(pack.path.c_str(), "rb");
        if (!file) continue;

        char magic[4];
        uint32_t header[4];    // version, scale, sprite count, team colour
        if (fread(magic, 4, 1, file) == 1 && fread(header, sizeof(header), 1, file) == 1
            && memcmp(magic, "KHDS", 4) == 0 && header[0] == 1 && header[1] == SCALE) {
            pack.team_color = header[3];
            PackSprite s;
            for (uint32_t i = 0; i < header[2] && fread(&s, sizeof(s), 1, file) == 1; ++i) {
                if (s.width <= 0 || s.height <= 0 || s.width > 4096 || s.height > 4096) continue;
                HdSprite &sprite = sprites[SpriteKey(
                    s.original_width, s.original_height, s.hash, s.mirrored != 0)];
                sprite.pack = (int)packs.size();
                sprite.x = s.x;
                sprite.y = s.y;
                sprite.width = s.width;
                sprite.height = s.height;
                sprite.offset = s.offset;
            }
            packs.push_back(pack);
        }
        fclose(file);
    }
    enabled = !sprites.empty();

    for (auto name : map_names) {
        HdMap map;
        map.path = std::string(game_data_installation_dir) + "/HD/" + name + ".hdm";
        FILE *file = fopen(map.path.c_str(), "rb");
        if (!file) continue;

        char magic[4];
        uint32_t header[6];    // version, scale, width, height, fingerprints
        if (fread(magic, 4, 1, file) == 1 && fread(header, sizeof(header), 1, file) == 1
            && memcmp(magic, "KHDM", 4) == 0 && header[0] == 1 && header[1] == SCALE
            && header[2] - 1 < 1024 && header[3] - 1 < 1024) {
            map.width = header[2];
            map.height = header[3];
            map.lower = header[4];
            map.upper = header[5];
            maps.push_back(map);
        }
        fclose(file);
    }
}

// FNV-1a over the stored pixels: the same picture is recognised in every level file.
static uint32_t hash_pixels(const DrawHandlerData_Units *sprite) {
    const unsigned char *p = sprite->sprite_data, *end = p;
    if (sprite->type == 2) {
        for (int y = 0; y < sprite->height; ++y) end += *end;
    } else {
        end += sprite->width * sprite->height;
    }
    uint32_t hash = 0x811C9DC5;
    for (; p != end; ++p) hash = (hash ^ *p) * 0x01000193;
    return hash;
}

// A few pixels of many tiles, enough to tell the maps apart and cheap enough for every frame.
static uint32_t map_fingerprint(MapdScrlImage *layer) {
    uint32_t hash = 0x811C9DC5;
    int count = layer->num_x_tiles * layer->num_y_tiles;
    MapdScrlImageTile **tiles = layer->tiles;
    for (int i = 0; i < count; i += 7) {
        for (int k = 5; k < TILE * TILE; k += 331) {
            hash = (hash ^ (tiles[i] ? tiles[i]->pixels[k] : 0)) * 0x01000193;
        }
    }
    return hash;
}

static bool load_map(HdMap &map) {
    if (!map.blocks.empty()) return true;
    size_t tiles = map.width * map.height;
    uint32_t cover_count = 0;
    map.blocks.resize(tiles * TILE * TILE * BLOCK);
    map.cover_index.resize(tiles);
    FILE *file = fopen(map.path.c_str(), "rb");
    bool ok = file && fseek(file, 28, SEEK_SET) == 0
        && fread(map.blocks.data(), map.blocks.size(), 1, file) == 1
        && fread(map.cover_index.data(), tiles * 2, 1, file) == 1
        && fread(&cover_count, 4, 1, file) == 1 && cover_count <= tiles;
    if (ok && cover_count) {
        map.cover.resize(cover_count * TILE * TILE * COVER);
        ok = fread(map.cover.data(), map.cover.size(), 1, file) == 1;
    }
    if (file) fclose(file);
    for (auto i : map.cover_index) ok = ok && i <= cover_count;
    if (!ok) map.blocks.clear();
    return ok;
}

static void decode_block(const unsigned char *in, uint32_t out[SCALE * SCALE]) {
    uint32_t colors[4];
    for (int i = 0; i < 4; ++i) {
        colors[i] = 0xFF000000;
        for (int c = 0; c < 3; ++c) colors[i] |= (uint32_t)((in[c] * (3 - i) + in[c + 3] * i + 1) / 3) << 8 * c;
    }
    for (int i = 0; i < SCALE * SCALE; ++i) out[i] = colors[in[6 + i / 4] >> i % 4 * 2 & 3];
}

static HdSprite *find_sprite(const DrawHandlerData_Units *original, bool mirrored) {
    auto same_size = sprites.lower_bound(SpriteKey(original->width, original->height, 0, false));
    if (same_size == sprites.end() || std::get<0>(same_size->first) != original->width
        || std::get<1>(same_size->first) != original->height) {
        return nullptr;
    }
    auto found = sprites.find(SpriteKey(original->width, original->height, hash_pixels(original), mirrored));
    if (found == sprites.end()) return nullptr;

    // pixels are read when a sprite first appears
    HdSprite &sprite = found->second;
    if (sprite.pixels.empty()) {
        std::vector<unsigned char> pixels(sprite.width * sprite.height * 5);
        FILE *file = fopen(packs[sprite.pack].path.c_str(), "rb");
        bool ok = file && fseek(file, sprite.offset, SEEK_SET) == 0
            && fread(pixels.data(), pixels.size(), 1, file) == 1;
        if (file) fclose(file);
        if (!ok) {
            sprites.erase(found);
            return nullptr;
        }
        sprite.pixels.swap(pixels);
    }
    return &sprite;
}

static uint32_t palette_color(int index) {
    if (!render_current_palette) return index * 0x010101;
    const PaletteEntry &e = render_current_palette->entires[index];
    return e.peRed << 16 | e.peGreen << 8 | e.peBlue;
}

// Copies what has been drawn into the surface since the last call to the large frame.
static void copy_to_frame(const DetailRect &r, bool mark) {
    for (int y = r.y; y < r.y + r.height; ++y) {
        for (int x = r.x; x < r.x + r.width; ++x) {
            int i = y * surface_width + x;
            bool replaced = surface[i] == MARK && moved[i];
            if (replaced && moved[i] == IN_FRAME) continue;
            uint32_t color = replaced ? 0 : 0xFF000000 | palette_color(surface[i]);
            uint32_t *out = &frame[(y * surface_width * SCALE + x) * SCALE];
            for (int row = 0; row < SCALE; ++row, out += surface_width * SCALE) {
                std::fill(out, out + SCALE, color);
            }
            if (mark) {
                surface[i] = MARK;
                moved[i] = IN_FRAME;
            }
        }
    }
}

void hd_begin_frame(unsigned char *pixels, int width, int height) {
    if (!loaded) load_packs();
    surface = pixels;
    if (surface_width != width || surface_height != height) {
        surface_width = width;
        surface_height = height;
        frame.clear();
        moved.clear();
    }
    if (!rects.empty()) {
        std::fill(moved.begin(), moved.end(), 0);
        rects.clear();
    } else if (ground >= 0) {
        std::fill(moved.begin(), moved.end(), 0);
    }
    ground = -1;
    chunks.clear();
}

static void prepare_frame() {
    if (frame.empty()) frame.resize(surface_width * surface_height * SCALE * SCALE);
    if (moved.empty()) moved.resize(surface_width * surface_height);
}

// The border of the explored area: soft instead of a pattern of black pixels.
static void draw_fog(MapdScrlImage *layer, int x, int y, int left, int top, int right, int bottom) {
    static const int PAD = 16, RADIUS = 5;
    static std::vector<unsigned char> dark, buffer;
    int width = right - left + 2 * PAD, height = bottom - top + 2 * PAD;
    dark.resize(width * height);
    buffer.resize(width * height);
    int color = 0;
    bool any = false;
    for (int row = 0; row < height; ++row) {
        int my = std::min(std::max(top - PAD + row - y, 0), layer->num_y_tiles * TILE - 1);
        for (int column = 0; column < width;) {
            int mx = std::min(std::max(left - PAD + column - x, 0), layer->num_x_tiles * TILE - 1);
            int count = std::min(TILE - mx % TILE, width - column);
            auto tile = layer->tiles[my / TILE * layer->num_x_tiles + mx / TILE];
            unsigned char *out = &dark[row * width + column];
            column += count;
            if (!tile) {
                memset(out, 0, count);
                continue;
            }
            const unsigned char *in = tile->pixels + my % TILE * TILE + mx % TILE;
            bool opaque = tile->flags & 1;
            for (int i = 0; i < count; ++i) {
                bool set = opaque || in[i];
                if (set) {
                    color = in[i];
                    any = true;
                }
                out[i] = set ? 255 : 0;
            }
        }
    }
    if (!any) return;

    // twice the average of 2 * RADIUS + 1 pixels in both directions
    static const int SIZE = 2 * RADIUS + 1;
    static std::vector<uint32_t> sums;
    sums.resize(width);
    for (int pass = 0; pass < 2; ++pass) {
        for (int row = 0; row < height; ++row) {
            const unsigned char *in = &dark[row * width];
            unsigned char *out = &buffer[row * width];
            uint32_t sum = in[0] * (RADIUS + 1);
            for (int i = 0; i < RADIUS; ++i) sum += in[i];
            for (int i = 0; i < width; ++i) {
                sum += in[std::min(i + RADIUS, width - 1)] - in[std::max(i - RADIUS - 1, 0)];
                out[i] = sum / SIZE;
            }
        }
        for (int i = 0; i < width; ++i) {
            sums[i] = buffer[i] * (RADIUS + 1);
            for (int row = 0; row < RADIUS; ++row) sums[i] += buffer[row * width + i];
        }
        for (int row = 0; row < height; ++row) {
            const unsigned char *add = &buffer[std::min(row + RADIUS, height - 1) * width];
            const unsigned char *remove = &buffer[std::max(row - RADIUS - 1, 0) * width];
            unsigned char *out = &dark[row * width];
            for (int i = 0; i < width; ++i) {
                sums[i] += add[i] - remove[i];
                out[i] = sums[i] / SIZE;
            }
        }
    }

    uint32_t rgb = palette_color(color);
    for (int ty = top; ty < bottom; ty += TILE) {
        for (int tx = left; tx < right; tx += TILE) {
            int x0 = right, x1 = left, y0 = bottom, y1 = top;    // partly dark
            for (int sy = ty; sy < std::min(ty + TILE, bottom); ++sy) {
                for (int sx = tx; sx < std::min(tx + TILE, right); ++sx) {
                    int a = dark[(sy - top + PAD) * width + sx - left + PAD];
                    if (a >= 252) {
                        surface[sy * surface_width + sx] = color;
                    } else if (a > 2) {
                        x0 = std::min(x0, sx);
                        x1 = std::max(x1, sx + 1);
                        y0 = std::min(y0, sy);
                        y1 = std::max(y1, sy + 1);
                    }
                }
            }
            if (x0 >= x1) continue;
            DetailRect r;
            r.x = x0;
            r.y = y0;
            r.width = x1 - x0;
            r.height = y1 - y0;
            copy_to_frame(r, true);
            rects.push_back(r);
            for (int sy = r.y; sy < r.y + r.height; ++sy) {
                for (int sx = r.x; sx < r.x + r.width; ++sx) {
                    int a = dark[(sy - top + PAD) * width + sx - left + PAD];
                    if (a <= 2) continue;
                    for (int row = 0; row < SCALE; ++row) {
                        auto out = (unsigned char *)&frame[((sy * SCALE + row) * surface_width + sx) * SCALE];
                        for (int i = 0; i < SCALE; ++i, out += 4) {
                            for (int c = 0; c < 3; ++c) {
                                out[c] = ((rgb >> 8 * c & 255) * a + out[c] * (255 - a)) / 255;
                            }
                            out[3] = a + out[3] * (255 - a) / 255;
                        }
                    }
                }
            }
        }
    }
}

bool hd_draw_map(
    MapdScrlImage *layer, int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
) {
    if (maps.empty() || layer->tile_x_size != TILE || layer->tile_y_size != TILE) return false;

    if (ground >= 0 && layer == map_fog_of_war_scrl) {
        if (x < 0) --x;
        if (y < 0) --y;
        int left = std::max(clip_left, 0), right = std::min(clip_right, surface_width);
        int top = std::max(clip_top, 0), bottom = std::min(clip_bottom, surface_height);
        if (left < right && top < bottom) draw_fog(layer, x + clip_left, y + clip_top, left, top, right, bottom);
        return true;
    }

    int index = -1;
    bool lower = false;
    uint32_t fingerprint = 0;
    for (int i = 0; i < (int)maps.size(); ++i) {
        if (maps[i].width != layer->num_x_tiles || maps[i].height != layer->num_y_tiles) continue;
        if (!fingerprint) fingerprint = map_fingerprint(layer);
        lower = maps[i].lower == fingerprint;
        if (lower || (i == ground && maps[i].upper == fingerprint)) {
            index = i;
            break;
        }
    }
    if (index < 0) return false;
    HdMap &map = maps[index];
    if (!load_map(map)) {
        maps.erase(maps.begin() + index);
        return false;
    }

    // the original draws maps one pixel further when they start outside of the screen
    if (x < 0) --x;
    if (y < 0) --y;
    x += clip_left;
    y += clip_top;
    int width = map.width * TILE, height = map.height * TILE;
    int left = std::max(std::max(clip_left, 0), x), right = std::min(std::min(clip_right, surface_width), x + width);
    int top = std::max(std::max(clip_top, 0), y), bottom = std::min(std::min(clip_bottom, surface_height), y + height);
    if (left >= right || top >= bottom) return true;
    prepare_frame();

    if (lower) {
        ground = index;
        for (int row = top; row < bottom; ++row) {
            memset(surface + row * surface_width + left, MARK, right - left);
            memset(&moved[row * surface_width + left], IN_GROUND, right - left);
        }
        for (int cy = (top - y) / CHUNK; cy * CHUNK < bottom - y; ++cy) {
            for (int cx = (left - x) / CHUNK; cx * CHUNK < right - x; ++cx) {
                GroundChunk chunk;
                chunk.id = index << 20 | cy << 10 | cx;
                chunk.x = x + cx * CHUNK;
                chunk.y = y + cy * CHUNK;
                chunks.push_back(chunk);
            }
        }
        return true;
    }

    for (int ty = (top - y) / TILE; ty * TILE < bottom - y; ++ty) {
        for (int tx = (left - x) / TILE; tx * TILE < right - x; ++tx) {
            int cover_index = map.cover_index[ty * map.width + tx];
            if (!cover_index) continue;
            const unsigned char *cover = &map.cover[(cover_index - 1) * TILE * TILE * COVER];

            // where something is behind it
            int x0 = right, x1 = left, y0 = bottom, y1 = top;
            for (int sy = std::max(top, y + ty * TILE); sy < std::min(bottom, y + (ty + 1) * TILE); ++sy) {
                for (int sx = std::max(left, x + tx * TILE); sx < std::min(right, x + (tx + 1) * TILE); ++sx) {
                    int i = sy * surface_width + sx;
                    if (surface[i] == MARK && moved[i] == IN_GROUND) continue;
                    uint64_t alpha;
                    memcpy(&alpha, cover + ((sy - y - ty * TILE) * TILE + sx - x - tx * TILE) * COVER, COVER);
                    if (!alpha) continue;
                    x0 = std::min(x0, sx);
                    x1 = std::max(x1, sx + 1);
                    y0 = std::min(y0, sy);
                    y1 = std::max(y1, sy + 1);
                }
            }
            if (x0 >= x1) continue;
            DetailRect r;
            r.x = x0;
            r.y = y0;
            r.width = x1 - x0;
            r.height = y1 - y0;
            copy_to_frame(r, true);
            rects.push_back(r);

            for (int sy = y0; sy < y1; ++sy) {
                for (int sx = x0; sx < x1; ++sx) {
                    int mx = sx - x, my = sy - y;
                    const unsigned char *alpha = cover + ((my - ty * TILE) * TILE + mx - tx * TILE) * COVER;
                    uint32_t block[SCALE * SCALE];
                    decode_block(&map.blocks[(my * width + mx) * BLOCK], block);
                    auto out = &frame[(sy * surface_width * SCALE + sx) * SCALE];
                    for (int i = 0; i < SCALE * SCALE; ++i) {
                        int a = (alpha[i / 2] >> i % 2 * 4 & 15) * 17;
                        auto to = (unsigned char *)&out[i / SCALE * surface_width * SCALE + i % SCALE];
                        for (int c = 0; c < 4; ++c) {
                            int light = block[i] >> 8 * c & 255;
                            if (dimmed && c < 3) light >>= 1;
                            to[c] = (light * a + to[c] * (255 - a)) / 255;
                        }
                    }
                }
            }
        }
    }
    return true;
}

static void load_chunk(int id, int size, uint32_t *out) {
    const HdMap &map = maps[id >> 20];
    int left = (id & 1023) * CHUNK, top = (id >> 10 & 1023) * CHUNK;
    int per_pixel = size / CHUNK, step = SCALE / per_pixel;
    int width = map.width * TILE, height = map.height * TILE;
    for (int y = 0; y < CHUNK; ++y) {
        for (int x = 0; x < CHUNK; ++x) {
            uint32_t block[SCALE * SCALE] = {};
            if (left + x < width && top + y < height) {
                decode_block(&map.blocks[((top + y) * width + left + x) * BLOCK], block);
            }
            for (int py = 0; py < per_pixel; ++py) {
                for (int px = 0; px < per_pixel; ++px) {
                    uint32_t sum[3] = {};
                    for (int k = 0; k < step * step; ++k) {
                        uint32_t p = block[(py * step + k / step) * SCALE + px * step + k % step];
                        for (int c = 0; c < 3; ++c) sum[c] += p >> 8 * c & 255;
                    }
                    int n = step * step;
                    out[(y * per_pixel + py) * size + x * per_pixel + px] =
                        0xFF000000 | sum[2] / n << 16 | sum[1] / n << 8 | sum[0] / n;
                }
            }
        }
    }
}

void hd_draw_ground() {
    if (chunks.empty()) return;
    if (!gRenderer->DrawGround(surface_width, surface_height, CHUNK, SCALE, dimmed, chunks, load_chunk)) {
        maps.clear();    // go on with the original art
    }
}

bool hd_is_replaced(int offset) {
    return surface[offset] == MARK && !moved.empty() && moved[offset];
}

bool hd_draw_sprite(
    const DrawHandlerData_Units *original, bool mirrored, const unsigned char *team_palette,
    int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
) {
    if (!enabled) return false;
    HdSprite *sprite = find_sprite(original, mirrored);
    if (!sprite) return false;

    int left = std::max(clip_left, 0), top = std::max(clip_top, 0);
    int right = std::min(clip_right, surface_width), bottom = std::min(clip_bottom, surface_height);
    int sx = (clip_left + x) * SCALE + sprite->x, sy = (clip_top + y) * SCALE + sprite->y;
    int x0 = std::max(sx, left * SCALE), x1 = std::min(sx + sprite->width, right * SCALE);
    int y0 = std::max(sy, top * SCALE), y1 = std::min(sy + sprite->height, bottom * SCALE);
    if (x0 >= x1 || y0 >= y1) return true;

    prepare_frame();
    DetailRect r;
    r.x = x0 / SCALE;
    r.y = y0 / SCALE;
    r.width = (x1 - 1) / SCALE + 1 - r.x;
    r.height = (y1 - 1) / SCALE + 1 - r.y;
    copy_to_frame(r, true);
    rects.push_back(r);

    // the art is painted in the first player's colour; other players get theirs
    uint32_t painted = packs[sprite->pack].team_color, team = painted;
    if (team_palette) {
        // the game keeps palettes 256 byte aligned inside a larger allocation
        auto aligned = (const unsigned char *)(((uintptr_t)team_palette + 255) & ~(uintptr_t)255);
        team = palette_color(aligned[TEAM_COLOR_INDEX]);
        if (dimmed) team = (team & 0x7F7F7F) << 1;
    }
    int team_r = team >> 16 & 255, team_g = team >> 8 & 255, team_b = team & 255;
    int painted_r = painted >> 16 & 255, painted_g = painted >> 8 & 255, painted_b = painted & 255;
    bool recolor = std::abs(team_r - painted_r) + std::abs(team_g - painted_g) + std::abs(team_b - painted_b) > 24;
    int painted_light = std::max(1, painted_r * 2 + painted_g * 3 + painted_b);

    const unsigned char *mask = &sprite->pixels[sprite->width * sprite->height * 4];
    for (int py = y0; py < y1; ++py) {
        int row = (py - sy) * sprite->width;
        const unsigned char *in = &sprite->pixels[(row + x0 - sx) * 4];
        const unsigned char *m = mask + row + x0 - sx;
        auto out = (unsigned char *)&frame[py * surface_width * SCALE + x0];
        for (int px = x0; px < x1; ++px, in += 4, out += 4, ++m) {
            int a = in[3];
            if (!a) continue;
            int b = in[0], g = in[1], r = in[2];
            if (recolor && *m) {
                int light = r * 2 + g * 3 + b;
                r += (std::min(a, team_r * light / painted_light) - r) * *m / 255;
                g += (std::min(a, team_g * light / painted_light) - g) * *m / 255;
                b += (std::min(a, team_b * light / painted_light) - b) * *m / 255;
            }
            if (dimmed) {
                r >>= 1;
                g >>= 1;
                b >>= 1;
            }
            out[0] = b + out[0] * (255 - a) / 255;
            out[1] = g + out[1] * (255 - a) / 255;
            out[2] = r + out[2] * (255 - a) / 255;
            out[3] = a + out[3] * (255 - a) / 255;
        }
    }
    return true;
}

void hd_end_frame() {
    if (rects.empty()) return;
    for (auto &r : rects) {
        // one more original pixel on every side, so smooth scaling finds the right neighbours
        int right = std::min(r.x + r.width + 1, surface_width);
        int bottom = std::min(r.y + r.height + 1, surface_height);
        r.x = std::max(r.x - 1, 0);
        r.y = std::max(r.y - 1, 0);
        r.width = right - r.x;
        r.height = bottom - r.y;
        copy_to_frame(r, false);
    }
    if (!gRenderer->DrawDetails(surface_width, surface_height, SCALE, frame.data(), rects)) {
        enabled = false;    // no texture this large: go on with the original art
        maps.clear();
    }
}

void hd_set_dimmed(bool value) {
    dimmed = value;
}

MobdSprtImage *hd_text_image(const char *text, const MobdSprtImage *letter) {
    // the replacement is found like any other: the text itself takes the place of the original pixels
    struct TextImage {
        MobdSprtImage image;
        std::vector<unsigned char> data;
    };
    static const int WIDTH = 32;
    static std::map<std::string, TextImage> images;
    if (!loaded) load_packs();
    if (strlen(text) > WIDTH) return nullptr;
    TextImage &t = images[text];
    if (t.data.empty()) {
        t.data.resize(sizeof(DrawHandlerData_Units) + WIDTH);
        auto original = (DrawHandlerData_Units *)t.data.data();
        original->width = WIDTH;
        original->height = 1;
        memcpy(original->sprite_data, text, strlen(text));
    }
    auto original = (DrawHandlerData_Units *)t.data.data();
    t.image = *letter;
    t.image.flags = 0;
    t.image.data = original;
    return find_sprite(original, false) ? &t.image : nullptr;
}

void hd_prepare_main_menu() {
    if (!loaded) load_packs();
    for (auto &pack : packs) {
        if (pack.path.find("/menu.hds") == std::string::npos) continue;
        // the pictures of a plate, normal and pressed; its box only began at x = 20
        for (int i : { 4, 7 }) {
            currently_running_lvl_mobd[MOBD_79].items->_[i]->ptr_10->pstru0->x = 3 * 256;
        }
    }
}
