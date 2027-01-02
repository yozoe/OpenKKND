#include "src/HdSprites.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iterator>
#include <map>
#include <string>
#include <tuple>
#include <vector>

#include "src/kknd.h"
#include "src/Map.h"
#include "src/Render.h"
#include "src/_unsorted_data.h"
#include "src/Infrastructure/Renderer/Renderer.h"

using Infrastructure::GroundChunk;
using Infrastructure::Picture;
using Infrastructure::PicturePage;

extern Palette *render_current_palette;
extern std::shared_ptr<Infrastructure::Renderer> gRenderer;

static const char *const pack_names[] = {
    "rifleman", "pickup", "dirtbike", "menu", "ingame_menu", "menu_glyphs", "sidebar",
    "swat", "flamer", "rpg_launcher", "sapper", "sniper", "saboteur", "technician", "general",
    "atv", "atv_flamethrower", "autocannon_tank", "anaconda_tank", "barrage_craft", "oil_tanker", "mobile_derrick",
    "drillrig", "mobile_outpost", "bomber",
    "berserker", "pyromaniac", "shotgunner", "rioter", "chieftan", "vandal", "mekanik", "bazooka", "crazy_harry",
    "dire_wolf", "bike_sidecar", "monster_truck", "giant_scorpion", "war_mastodon", "giant_beetle", "missile_crab",
    "mute_oil_tanker", "mute_mobile_derrick", "clanhall_wagon", "mute_drillrig", "wasp",
    "outpost", "machine_shop", "power_station", "guard_tower", "cannon_tower", "missile_battery", "research_lab",
    "repair_bay", "detention_center", "clanhall", "blacksmith", "beast_enclosure", "mute_power_station",
    "machinegun_nest", "grapeshot_tower", "rotary_cannon", "alchemy_hall", "menagerie", "holding_pen", "tech_bunker", "hut",
    "explosions", "effects", "flame_jet", "debris", "oil_patch",
    "cursors", "projectiles", "dire_wolf_death", "sidebar_extra", "plasma_tank",
    "sentinel_droid", "mech", "gort",
    "swat_death", "flamer_death", "technician_death",
    "rifleman_death", "sapper_death", "saboteur_death", "rpg_launcher_death", "sniper_death", "general_death",
    "berserker_death", "pyromaniac_death", "shotgunner_death", "rioter_death", "vandal_death", "mekanik_death",
    "bazooka_death", "crazy_harry_death", "chieftan_death"
};
// What drives in crowds. Each gets a soft dark rim, as the original has in its pixels, so that vehicles standing close
// together in the same colour can be told apart.
static const char *const rimmed_names[] = {
    "pickup", "dirtbike", "atv", "atv_flamethrower", "autocannon_tank", "anaconda_tank", "barrage_craft", "oil_tanker",
    "mobile_derrick", "mobile_outpost", "dire_wolf", "bike_sidecar", "monster_truck", "giant_scorpion", "war_mastodon",
    "giant_beetle", "missile_crab", "mute_oil_tanker", "mute_mobile_derrick", "clanhall_wagon",
    "plasma_tank", "sentinel_droid", "mech", "gort"
};
static const int RIM = 12;                // HD pixels
static const char *const map_names[] = {
    "menu", "menu_multiplayer", "menu_new_game", "menu_load_missions", "menu_new_missions", "menu_kaos_mode",
    "wait", "briefing_1", "briefing_2", "mission_pictures"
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
    int number;                           // in hd_sprites
    bool readable;                        // its pixels have been read before
    std::vector<unsigned char> pixels;    // BGRA premultiplied, then the team colour mask; empty while a texture has them
};
struct HdPack {
    std::string path;
    uint32_t team_color;
    bool menu;    // stays bright while an open menu darkens the level
    int rim;      // wider on every side than in the file by this many HD pixels
};
struct PackSprite {
    uint32_t hash, original_width, original_height, mirrored;
    int32_t x, y, width, height;
    uint32_t offset;
};

typedef std::tuple<int, int, uint32_t, bool> SpriteKey;    // original width, height, hash, mirrored
static std::map<SpriteKey, HdSprite> sprites;
static std::vector<HdSprite *> hd_sprites;
static std::vector<HdPack> packs;
static bool loaded = false, enabled = false, dimmed = false, original_only = false;

// The ground, one block of SCALE x SCALE pixels for every original pixel.
struct HdMap {
    std::string path;
    uint32_t lower, upper;                   // fingerprints of the original layers
    int width, height;                       // in tiles, with the margins
    int margin;                              // additional tiles left and right of the original, for wide displays
    int version;                             // 3: put together from tiles of several files, see load_tiles()
    long blocks_offset;                      // in the file
    std::vector<unsigned char> blocks;       // two BGR colours, then 2 bits per pixel between them
    std::vector<uint16_t> cover_index;       // for every tile, 0 if there is nothing in front
    std::vector<unsigned char> cover;        // 4 bits per pixel, how much of it is in front
};
static const int BLOCK = 10, COVER = 8;      // bytes for one original pixel
static std::vector<HdMap> maps;
static int ground = -1;                      // the map in this frame
static std::vector<GroundChunk> chunks;
static int ground_version = 0;               // part of the chunk ids, so that a changed map gets new textures

static unsigned char *surface;
static int surface_width, surface_height;
static std::vector<unsigned char> moved;     // for marked pixels, what is there
static const unsigned char IN_PICTURES = 1, IN_GROUND = 2;

struct Rect {
    int x, y, width, height;    // in original pixels
};
// What the graphics card draws between the ground and the surface, in this order.
static std::vector<Picture> pictures;
static std::vector<PicturePage> pages;       // of this frame, only the first page_count
static int page_count;
static int patch_page, patch_x, patch_y, patch_height;    // free place for the next patch
enum PictureKind : uint64_t { SPRITE = 1, COVER_TILE, PUFF_SHAPE, GLOW, CASING };    // the upper bits of the id

#ifdef __EMSCRIPTEN__
FILE *host_open_start(const char *path, int size);    // mac/platform.cpp: fopen() would fetch the whole file
#endif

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
            pack.menu = strstr(name, "menu") != nullptr;
            pack.rim = 0;
            for (auto rimmed : rimmed_names) if (strcmp(name, rimmed) == 0) pack.rim = RIM;
            PackSprite s;
            for (uint32_t i = 0; i < header[2] && fread(&s, sizeof(s), 1, file) == 1; ++i) {
                if (s.width <= 0 || s.height <= 0 || s.width > 4096 || s.height > 4096) continue;
                HdSprite &sprite = sprites[SpriteKey(
                    s.original_width, s.original_height, s.hash, s.mirrored != 0)];
                sprite.pack = (int)packs.size();
                sprite.x = s.x - pack.rim;
                sprite.y = s.y - pack.rim;
                sprite.width = s.width + 2 * pack.rim;
                sprite.height = s.height + 2 * pack.rim;
                sprite.offset = s.offset;
                sprite.readable = false;
                sprite.pixels.clear();
            }
            packs.push_back(pack);
        }
        fclose(file);
    }
    enabled = !sprites.empty();
    for (auto &i : sprites) {
        i.second.number = (int)hd_sprites.size();
        hd_sprites.push_back(&i.second);
    }

    std::vector<std::string> names(std::begin(map_names), std::end(map_names));
    for (auto group : { "surv", "mute", "mlti" }) {
        for (int i = 1; i <= 25; ++i) {
            char name[16];
            snprintf(name, sizeof(name), "%s_%02d", group, i);
            names.push_back(name);
        }
    }
    for (auto &name : names) {
        HdMap map;
        map.path = std::string(game_data_installation_dir) + "/HD/" + name + ".hdm";
#ifdef __EMSCRIPTEN__
        FILE *file = host_open_start(map.path.c_str(), 64);
#else
        FILE *file = fopen(map.path.c_str(), "rb");
#endif
        if (!file) continue;

        char magic[4];
        uint32_t header[6];    // version, scale, width, height, fingerprints
        uint32_t margin = 0;   // only in version 2
        if (fread(magic, 4, 1, file) == 1 && fread(header, sizeof(header), 1, file) == 1
            && memcmp(magic, "KHDM", 4) == 0 && header[1] == SCALE
            && header[2] - 1 < 1024 && header[3] - 1 < 1024
            && (header[0] == 1 || ((header[0] == 2 || header[0] == 3) && fread(&margin, 4, 1, file) == 1 && margin * 2 < header[2]))) {
            map.version = header[0];
            map.width = header[2];
            map.height = header[3];
            map.lower = header[4];
            map.upper = header[5];
            map.margin = margin;
            map.blocks_offset = ftell(file);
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

static void decode_block(const unsigned char *in, uint32_t out[SCALE * SCALE]) {
    uint32_t colors[4];
    for (int i = 0; i < 4; ++i) {
        colors[i] = 0xFF000000;
        for (int c = 0; c < 3; ++c) colors[i] |= (uint32_t)((in[c] * (3 - i) + in[c + 3] * i + 1) / 3) << 8 * c;
    }
    for (int i = 0; i < SCALE * SCALE; ++i) out[i] = colors[in[6 + i / 4] >> i % 4 * 2 & 3];
}

// The reverse, for colours without alpha.
static void encode_block(const uint32_t in[SCALE * SCALE], unsigned char *out) {
    int low = 0, high = 0, lights[SCALE * SCALE];
    for (int i = 0; i < SCALE * SCALE; ++i) {
        lights[i] = (in[i] >> 16 & 255) * 2 + (in[i] >> 8 & 255) * 3 + (in[i] & 255);
        if (lights[i] < lights[low]) low = i;
        if (lights[i] > lights[high]) high = i;
    }
    int range = std::max(1, lights[high] - lights[low]);
    int sums[4][3] = {}, counts[4] = {};
    memset(out + 6, 0, 4);
    for (int i = 0; i < SCALE * SCALE; ++i) {
        int step = ((lights[i] - lights[low]) * 6 + range) / (2 * range);
        out[6 + i / 4] |= step << i % 4 * 2;
        ++counts[step];
        for (int c = 0; c < 3; ++c) sums[step][c] += in[i] >> 8 * c & 255;
    }
    for (int c = 0; c < 3; ++c) {
        out[c] = sums[0][c] / counts[0];
        out[c + 3] = counts[3] ? sums[3][c] / counts[3] : out[c];
    }
}

// A map of version 3 holds only what was painted for it, in cells of 8 x 8 blocks. Every tile says from which file, picture and
// place it comes, so the maps share their tiles. Where neighbours do not continue each other, they are blended,
// as in paste() in art/prototype/reuse_map.py.
struct TilePicture {
    uint32_t y, x, height, width;    // place in its own map, size in tiles
    std::vector<uint32_t> cells;     // 4 x 4 for every tile, 0 if it is not stored
};
struct TileFile {
    std::vector<TilePicture> pictures;
    std::vector<uint32_t> used;      // for every cell: its number in memory + 1
};
struct TileRef {
    uint16_t file, picture, y, x;
};
static const int CELL = 8, CELL_BYTES = CELL * CELL * BLOCK, TILE_CELLS = TILE / CELL;
static const int BORDER = 6;         // blocks on both sides of the edge of a tile that are blended

static bool open_tiles(FILE *file, HdMap *map, TileFile &tiles, std::vector<std::string> *names, uint32_t &cells) {
    char magic[4];
    uint32_t h[10];    // version, scale, width, height, fingerprints, margin, other files, pictures, cells
    if (fread(magic, 4, 1, file) != 1 || fread(h, sizeof(h), 1, file) != 1 || memcmp(magic, "KHDM", 4) != 0
        || h[0] != 3 || h[1] != SCALE || h[7] > 64 || h[8] > 4096 || h[9] > 1 << 20) {
        return false;
    }
    if (map && ((int)h[2] != map->width || (int)h[3] != map->height || h[6])) return false;
    for (uint32_t i = 0; i < h[7]; ++i) {
        char name[17] = {};
        if (fread(name, 16, 1, file) != 1) return false;
        if (names) names->push_back(name);
    }
    tiles.pictures.resize(h[8]);
    for (auto &p : tiles.pictures) {
        if (fread(&p, 16, 1, file) != 1 || p.height - 1 >= 1024 || p.width - 1 >= 1024) return false;
    }
    cells = h[9];
    for (auto &p : tiles.pictures) {
        p.cells.resize(p.height * p.width * TILE_CELLS * TILE_CELLS);
        if (fread(p.cells.data(), p.cells.size() * 4, 1, file) != 1) return false;
        for (auto cell : p.cells) {
            if (cell > cells) return false;
        }
    }
    tiles.used.resize(cells);
    return true;
}

static bool load_tiles(HdMap &map, FILE *own) {
    std::string directory = map.path.substr(0, map.path.find_last_of('/') + 1);
    std::vector<std::string> names;
    std::vector<TileFile> files(1);
    std::vector<FILE *> handles(1, own);
    std::vector<TileRef> refs(map.width * map.height);
    uint32_t cells = 0, cover_count = 0;
    if (fseek(own, 0, SEEK_SET) != 0 || !open_tiles(own, &map, files[0], &names, cells)
        || fread(refs.data(), refs.size() * sizeof(TileRef), 1, own) != 1
        || fread(map.cover_index.data(), map.cover_index.size() * 2, 1, own) != 1
        || fread(&cover_count, 4, 1, own) != 1 || cover_count > refs.size()) {
        return false;
    }
    map.cover.resize(cover_count * TILE * TILE * COVER);
    bool ok = !cover_count || fread(map.cover.data(), map.cover.size(), 1, own) == 1;
    for (auto &name : names) {
        FILE *file = fopen((directory + name + ".hdm").c_str(), "rb");
        files.emplace_back();
        handles.push_back(file);
        ok = ok && file && open_tiles(file, nullptr, files.back(), nullptr, cells);
        if (!ok) break;
    }

    // which cells are needed: those of the tiles and one more on every side
    uint32_t count = 0;
    for (size_t i = 0; ok && i < refs.size(); ++i) {
        const TileRef &r = refs[i];
        ok = r.file < files.size() && r.picture < files[r.file].pictures.size();
        if (!ok) break;
        const TilePicture &p = files[r.file].pictures[r.picture];
        ok = r.y < p.height && r.x < p.width;
        int rows = p.height * TILE_CELLS, columns = p.width * TILE_CELLS;
        for (int y = r.y * TILE_CELLS - 1; ok && y <= (r.y + 1) * TILE_CELLS; ++y) {
            for (int x = r.x * TILE_CELLS - 1; ok && x <= (r.x + 1) * TILE_CELLS; ++x) {
                int cy = std::min(std::max(y, 0), rows - 1), cx = std::min(std::max(x, 0), columns - 1);
                uint32_t cell = p.cells[cy * columns + cx];
                ok = cell != 0;
                if (ok) files[r.file].used[cell - 1] = 1;
            }
        }
    }
    for (auto &f : files) {
        for (auto &u : f.used) {
            if (u) u = ++count;
        }
    }
    std::vector<unsigned char> memory(ok ? (size_t)count * CELL_BYTES : 0);
    for (size_t i = 0; ok && i < files.size(); ++i) {
        auto &used = files[i].used;
        long size = (long)used.size() * CELL_BYTES;
        ok = fseek(handles[i], 0, SEEK_END) == 0;
        long start = ftell(handles[i]) - size;    // the cells are at the end
        for (size_t a = 0; ok && a < used.size();) {
            size_t b = a;
            while (b < used.size() && used[b]) ++b;
            if (b > a) {
                ok = start > 0 && fseek(handles[i], start + (long)a * CELL_BYTES, SEEK_SET) == 0
                    && fread(&memory[(size_t)(used[a] - 1) * CELL_BYTES], (b - a) * CELL_BYTES, 1, handles[i]) == 1;
            }
            a = b + 1;
        }
    }
    for (size_t i = 1; i < handles.size(); ++i) {
        if (handles[i]) fclose(handles[i]);
    }
    if (!ok) return false;

    // y and x in blocks, relative to the tile
    auto block_at = [&](const TileRef &r, int y, int x) {
        const TileFile &f = files[r.file];
        const TilePicture &p = f.pictures[r.picture];
        y = std::min(std::max(r.y * TILE + y, 0), (int)p.height * TILE - 1);
        x = std::min(std::max(r.x * TILE + x, 0), (int)p.width * TILE - 1);
        uint32_t cell = p.cells[y / CELL * p.width * TILE_CELLS + x / CELL];
        return &memory[(size_t)(f.used[cell - 1] - 1) * CELL_BYTES + (y % CELL * CELL + x % CELL) * BLOCK];
    };
    for (int ty = 0; ty < map.height; ++ty) {
        for (int tx = 0; tx < map.width; ++tx) {
            const TileRef &r = refs[ty * map.width + tx];
            for (int y = 0; y < TILE; ++y) {
                int down = y < BORDER ? -1 : y >= TILE - BORDER ? 1 : 0;
                if (ty + down < 0 || ty + down >= map.height) down = 0;
                int from_edge = y < BORDER ? y : TILE - 1 - y;
                int wy = down ? 2 * (BORDER + from_edge) + 1 : 4 * BORDER;    // of 4 * BORDER
                for (int x = 0; x < TILE; ++x) {
                    unsigned char *out = &map.blocks[((size_t)(ty * TILE + y) * map.width * TILE + tx * TILE + x) * BLOCK];
                    int right = x < BORDER ? -1 : x >= TILE - BORDER ? 1 : 0;
                    if (tx + right < 0 || tx + right >= map.width) right = 0;
                    const unsigned char *own_block = block_at(r, y, x);
                    memcpy(out, own_block, BLOCK);
                    if (!down && !right) continue;

                    from_edge = x < BORDER ? x : TILE - 1 - x;
                    int wx = right ? 2 * (BORDER + from_edge) + 1 : 4 * BORDER;
                    const unsigned char *blocks[4];
                    int weights[4], number = 0;
                    bool same = true;
                    for (int k = 0; k < 4; ++k) {
                        int dy = k & 1 ? down : 0, dx = k & 2 ? right : 0;
                        if ((k & 1 && !down) || (k & 2 && !right)) continue;
                        const TileRef &n = refs[(ty + dy) * map.width + tx + dx];
                        blocks[number] = k ? block_at(n, y - dy * TILE, x - dx * TILE) : own_block;
                        same = same && blocks[number] == own_block;
                        // the third power: a long transition looks blurred
                        int w = (k & 1 ? 4 * BORDER - wy : wy) * (k & 2 ? 4 * BORDER - wx : wx) / 4;
                        weights[number++] = w * w / 64 * w / 64 + 1;
                    }
                    if (same) continue;
                    uint32_t pixels[SCALE * SCALE], sums[SCALE * SCALE][3] = {}, total = 0;
                    for (int k = 0; k < number; ++k) {
                        decode_block(blocks[k], pixels);
                        total += weights[k];
                        for (int i = 0; i < SCALE * SCALE; ++i) {
                            for (int c = 0; c < 3; ++c) sums[i][c] += (pixels[i] >> 8 * c & 255) * weights[k];
                        }
                    }
                    for (int i = 0; i < SCALE * SCALE; ++i) {
                        pixels[i] = sums[i][2] / total << 16 | sums[i][1] / total << 8 | sums[i][0] / total;
                    }
                    encode_block(pixels, out);
                }
            }
        }
    }
    return true;
}

static bool load_map(HdMap &map) {
    if (!map.blocks.empty()) return true;
    size_t tiles = map.width * map.height;
    uint32_t cover_count = 0;
    if (map.version == 3) {
        // levels are large: only one stays in memory
        for (auto &other : maps) {
            if (other.version != 3) continue;
            std::vector<unsigned char>().swap(other.blocks);
            std::vector<unsigned char>().swap(other.cover);
        }
    }
    map.blocks.resize(tiles * TILE * TILE * BLOCK);
    map.cover_index.resize(tiles);
    FILE *file = fopen(map.path.c_str(), "rb");
    bool ok;
    if (map.version == 3) {
        ok = file && load_tiles(map, file);
        cover_count = map.cover.size() / (TILE * TILE * COVER);
    } else {
        ok = file && fseek(file, map.blocks_offset, SEEK_SET) == 0
            && fread(map.blocks.data(), map.blocks.size(), 1, file) == 1
            && fread(map.cover_index.data(), tiles * 2, 1, file) == 1
            && fread(&cover_count, 4, 1, file) == 1 && cover_count <= tiles;
        if (ok && cover_count) {
            map.cover.resize(cover_count * TILE * TILE * COVER);
            ok = fread(map.cover.data(), map.cover.size(), 1, file) == 1;
        }
    }
    if (file) fclose(file);
    for (auto i : map.cover_index) ok = ok && i <= cover_count;
    if (!ok) map.blocks.clear();
    return ok;
}

// The average of each row and its neighbours up to the distance reach; rows become columns.
static void blur_rows(std::vector<unsigned char> &in, int width, int height, int reach) {
    std::vector<unsigned char> out(in.size());
    for (int y = 0; y < height; ++y) {
        const unsigned char *row = &in[(size_t)y * width];
        int sum = 0;
        for (int x = 0; x < reach && x < width; ++x) sum += row[x];
        for (int x = 0; x < width; ++x) {
            if (x + reach < width) sum += row[x + reach];
            if (x > reach) sum -= row[x - reach - 1];
            out[(size_t)x * height + y] = (unsigned char)(sum / (2 * reach + 1));
        }
    }
    in.swap(out);
}

// Takes the pixels as they are in the file and returns them wider by the rim, darkened round everything solid.
static std::vector<unsigned char> add_rim(const std::vector<unsigned char> &in, int width, int height, int rim) {
    int w = width + 2 * rim, h = height + 2 * rim;
    size_t size = (size_t)w * h;
    std::vector<unsigned char> out(size * 5), solid(size);
    for (int y = 0; y < height; ++y) {
        const unsigned char *row = &in[(size_t)y * width * 4], *mask = &in[((size_t)height * 4 + y) * width];
        size_t to = (size_t)(y + rim) * w + rim;
        memcpy(&out[to * 4], row, (size_t)width * 4);
        memcpy(&out[size * 4 + to], mask, width);
        for (int x = 0; x < width; ++x) solid[to + x] = row[x * 4 + 3] > 220 ? 255 : 0;    // shadows are fainter
    }
    for (int i = 0; i < 2; ++i) {
        blur_rows(solid, w, h, rim / 2 - 1);
        blur_rows(solid, h, w, rim / 2 - 1);
    }
    for (size_t i = 0; i < size; ++i) {
        int a = out[i * 4 + 3], dark = std::min(255, solid[i] * 2) * 205 / 255;
        out[i * 4 + 3] = (unsigned char)(a + (255 - a) * dark / 255);
    }
    return out;
}

static bool read_pixels(HdSprite &sprite) {
    int rim = packs[sprite.pack].rim, width = sprite.width - 2 * rim, height = sprite.height - 2 * rim;
    std::vector<unsigned char> pixels((size_t)width * height * 5);
    FILE *file = fopen(packs[sprite.pack].path.c_str(), "rb");
    bool ok = file && fseek(file, sprite.offset, SEEK_SET) == 0 && fread(pixels.data(), pixels.size(), 1, file) == 1;
    if (file) fclose(file);
    if (ok && rim) pixels = add_rim(pixels, width, height, rim);
    if (ok) sprite.pixels.swap(pixels);
    return ok;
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
    if (!sprite.readable) {
        if (!read_pixels(sprite)) {
            hd_sprites[sprite.number] = nullptr;
            sprites.erase(found);
            return nullptr;
        }
        sprite.readable = true;
    }
    return &sprite;
}

static uint32_t palette_color(int index) {
    if (!render_current_palette) return index * 0x010101;
    const PaletteEntry &e = render_current_palette->entires[index];
    return e.peRed << 16 | e.peGreen << 8 | e.peBlue;
}

static Picture &add_picture(uint64_t id, int page, int width, int height, float x, float y, float w, float h) {
    Picture p;
    p.id = id;
    p.page = page;
    p.width = p.right = width;
    p.height = p.bottom = height;
    p.left = p.top = 0;
    p.detailed = false;
    p.x = x;
    p.y = y;
    p.w = w;
    p.h = h;
    p.red = p.green = p.blue = p.alpha = 255;
    pictures.push_back(p);
    return pictures.back();
}

static int add_page(bool smooth) {
    if (page_count == (int)pages.size()) pages.emplace_back();
    PicturePage &page = pages[page_count];
    page.argb.resize(surface_width * surface_height);
    page.width = surface_width;
    page.height = surface_height;
    page.rows = 0;
    page.smooth = smooth;
    return page_count++;
}

// Makes place for a picture: original art that is there already becomes a picture itself, below the new one. What the
// game draws there later is in front.
static void move_surface(const Rect &r) {
    const uint64_t LOW = 0x0101010101010101ull;
    int x0 = r.x + r.width, x1 = r.x, y0 = r.y + r.height, y1 = r.y;
    for (int y = r.y; y < r.y + r.height; ++y) {
        const unsigned char *in = surface + y * surface_width, *m = &moved[y * surface_width];
        for (int x = r.x; x < r.x + r.width;) {
            if (x + 8 <= r.x + r.width) {
                uint64_t a, b;
                memcpy(&a, in + x, 8);
                memcpy(&b, m + x, 8);
                if (a == LOW * MARK && !((b - LOW) & ~b & LOW << 7)) {
                    x += 8;
                    continue;
                }
            }
            if (in[x] != MARK || !m[x]) {
                x0 = std::min(x0, x);
                x1 = std::max(x1, x + 1);
                y0 = std::min(y0, y);
                y1 = y + 1;
            }
            ++x;
        }
    }
    if (x0 < x1) {
        // One pixel more on each side, a copy of what stays in the surface: where a pixel of the display falls between the
        // two, graphics cards round differently, and the black background would show as a line.
        x0 = std::max(x0 - 1, 0);
        y0 = std::max(y0 - 1, 0);
        x1 = std::min(x1 + 1, surface_width);
        y1 = std::min(y1 + 1, surface_height);
        int width = x1 - x0, height = y1 - y0;
        if (patch_page >= 0 && patch_x + width > surface_width) {
            patch_x = 0;
            patch_y += patch_height;
            patch_height = 0;
        }
        if (patch_page < 0 || patch_y + height > surface_height) {
            patch_page = add_page(false);
            patch_x = patch_y = patch_height = 0;
        }
        PicturePage &page = pages[patch_page];
        if (patch_y > 0) {    // the gap above: under a lower patch there are still pixels of an earlier picture
            uint32_t *out = &page.argb[(patch_y - 1) * surface_width + patch_x];
            std::fill(out, out + width, 0);
        }
        for (int y = 0; y < height; ++y) {
            int i = (y0 + y) * surface_width + x0;
            uint32_t *out = &page.argb[(patch_y + y) * surface_width + patch_x];
            for (int x = 0; x < width; ++x, ++i) {
                out[x] = surface[i] == MARK && moved[i] ? 0 : 0xFF000000 | palette_color(surface[i]);
            }
            if (patch_x + width < surface_width) out[width] = 0;    // a gap to the next patch, for the same reason
        }
        if (patch_y + height < surface_height) {
            uint32_t *out = &page.argb[(patch_y + height) * surface_width + patch_x];
            std::fill(out, out + std::min(width + 1, surface_width - patch_x), 0);
        }
        Picture &p = add_picture(0, patch_page, page.width, page.height, x0, y0, width, height);
        p.left = patch_x;
        p.top = patch_y;
        p.right = patch_x + width;
        p.bottom = patch_y + height;
        patch_x += width + 1;
        patch_height = std::max(patch_height, height + 1);
        page.rows = std::min(std::max(page.rows, patch_y + height + 1), surface_height);
    }
    for (int y = r.y; y < r.y + r.height; ++y) {
        memset(surface + y * surface_width + r.x, MARK, r.width);
        memset(&moved[y * surface_width + r.x], IN_PICTURES, r.width);
    }
}

void hd_begin_frame(unsigned char *pixels, int width, int height) {
    if (!loaded) load_packs();
    surface = pixels;
    if (surface_width != width || surface_height != height) {
        surface_width = width;
        surface_height = height;
        moved.clear();
        pages.clear();
    }
    std::fill(moved.begin(), moved.end(), 0);
    pictures.clear();
    page_count = 0;
    patch_page = -1;
    ground = -1;
    chunks.clear();
}

static void prepare_frame() {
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
    uint32_t shades[256];
    for (int a = 0; a < 256; ++a) {
        shades[a] = a << 24;
        for (int c = 0; c < 24; c += 8) shades[a] |= (rgb >> c & 255) * a / 255 << c;
    }
    int number = -1;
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
            move_surface({ x0, y0, x1 - x0, y1 - y0 });
            if (number < 0) number = add_page(true);
        }
    }
    if (number < 0) return;
    // one picture for the whole screen: smooth between the original pixels
    PicturePage &page = pages[number];
    std::fill(page.argb.begin(), page.argb.end(), 0);
    page.rows = bottom;
    for (int sy = top; sy < bottom; ++sy) {
        const unsigned char *in = &dark[(sy - top + PAD) * width + PAD];
        uint32_t *out = &page.argb[sy * surface_width + left];
        for (int i = 0; i < right - left; ++i) out[i] = shades[in[i] > 2 ? in[i] : 0];
    }
    Picture &p = add_picture(0, number, page.width, page.height, left, top, right - left, bottom - top);
    p.left = left;
    p.top = top;
    p.right = right;
    p.bottom = bottom;
}

bool hd_draw_map(
    MapdScrlImage *layer, int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
) {
    if (layer->tile_x_size != TILE || layer->tile_y_size != TILE) return false;

    if (layer == map_fog_of_war_scrl) {
        if (!enabled && ground < 0) return false;    // no HD art: the original border
        prepare_frame();
        if (x < 0) --x;
        if (y < 0) --y;
        int left = std::max(clip_left, 0), right = std::min(clip_right, surface_width);
        int top = std::max(clip_top, 0), bottom = std::min(clip_bottom, surface_height);
        if (left < right && top < bottom) draw_fog(layer, x + clip_left, y + clip_top, left, top, right, bottom);
        return true;
    }
    if (maps.empty() || original_only) return false;

    int index = -1;
    bool lower = false;
    uint32_t fingerprint = 0;
    for (int i = 0; i < (int)maps.size(); ++i) {
        if (maps[i].width - 2 * maps[i].margin != layer->num_x_tiles || maps[i].height != layer->num_y_tiles) continue;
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
    x += clip_left - map.margin * TILE;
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
                chunk.id = ground_version << 25 | index << 16 | cy << 8 | cx;    // at most 1024 tiles, 4 in a chunk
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
            move_surface({ x0, y0, x1 - x0, y1 - y0 });
            uint64_t id = COVER_TILE << 60 | (uint64_t)ground_version << 48 | (uint64_t)index << 32 | ty << 16 | tx;
            Picture &p = add_picture(id, -1, TILE * SCALE, TILE * SCALE, x0, y0, x1 - x0, y1 - y0);
            p.detailed = true;
            p.left = (x0 - x - tx * TILE) * SCALE;
            p.top = (y0 - y - ty * TILE) * SCALE;
            p.right = p.left + (x1 - x0) * SCALE;
            p.bottom = p.top + (y1 - y0) * SCALE;
            if (dimmed) p.red = p.green = p.blue = 127;
        }
    }
    return true;
}

static void load_cover(uint64_t id, uint32_t *out) {
    const HdMap &map = maps[id >> 32 & 0xFFFF];
    int tx = id & 0xFFFF, ty = id >> 16 & 0xFFFF;
    const unsigned char *alpha = &map.cover[(map.cover_index[ty * map.width + tx] - 1) * TILE * TILE * COVER];
    for (int y = 0; y < TILE; ++y) {
        for (int x = 0; x < TILE; ++x, alpha += COVER) {
            uint32_t block[SCALE * SCALE];
            decode_block(&map.blocks[(size_t)((ty * TILE + y) * map.width * TILE + tx * TILE + x) * BLOCK], block);
            for (int i = 0; i < SCALE * SCALE; ++i) {
                int a = (alpha[i / 2] >> i % 2 * 4 & 15) * 17;
                uint32_t color = a << 24;
                for (int c = 0; c < 24; c += 8) color |= (block[i] >> c & 255) * a / 255 << c;
                out[((y * SCALE + i / SCALE) * TILE + x) * SCALE + i % SCALE] = color;
            }
        }
    }
}

static void load_chunk(int id, int size, uint32_t *out) {
    const HdMap &map = maps[id >> 16 & 511];
    int left = (id & 255) * CHUNK, top = (id >> 8 & 255) * CHUNK;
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

static std::vector<uint32_t> gallery_titles;    // width, height, then x, y of every picture but the first page

bool hd_gallery_title(int page, int *x, int *y, int *width, int *height) {
    if (page < 1 || (size_t)page * 2 + 2 > gallery_titles.size()) return false;
    *width = gallery_titles[0];
    *height = gallery_titles[1];
    *x = gallery_titles[page * 2];
    *y = gallery_titles[page * 2 + 1];
    return true;
}

// Puts a page of a .hdg file on the background of a menu. Returns the number of pages, 0 if a file is missing.
static int show_page(const char *name, const char *background, int page, std::vector<uint32_t> &titles) {
    if (!loaded) load_packs();
    auto map = std::find_if(maps.begin(), maps.end(), [&](const HdMap &m) {
        return m.path.find(background) != std::string::npos;
    });
    if (map == maps.end() || !load_map(*map)) return 0;

    FILE *file = fopen((std::string(game_data_installation_dir) + "/HD/" + name).c_str(), "rb");
    if (!file) return 0;
    char magic[4];
    uint32_t header[7];    // version, scale, pages, then the place on the screen in original pixels
    int pages = 0;
    if (fread(magic, 4, 1, file) == 1 && fread(header, sizeof(header), 1, file) == 1
        && memcmp(magic, "KHDG", 4) == 0 && header[0] == 2 && header[1] == SCALE && header[2] - 1 < 1000) {
        int x = header[3], y = header[4], width = header[5], height = header[6];
        int line = map->width * TILE;
        titles.resize(header[2] * 2);
        bool ok = fread(titles.data(), titles.size() * 4, 1, file) == 1;
        if (ok && x >= 0 && y >= 0 && width > 0 && height > 0 && x + width <= line - 2 * map->margin * TILE
            && y + height <= map->height * TILE) {
            pages = header[2];
            page = (page % pages + pages) % pages;
            fseek(file, (long)page * width * height * BLOCK, SEEK_CUR);
            for (int row = 0; row < height; ++row) {
                size_t at = (size_t)((y + row) * line + map->margin * TILE + x) * BLOCK;
                if (fread(&map->blocks[at], width * BLOCK, 1, file) != 1) break;
            }
            ground_version = (ground_version + 1) & 31;
        }
    }
    fclose(file);
    return pages;
}

int hd_show_gallery(int page) {
    return show_page("gallery.hdg", "menu_multiplayer", page, gallery_titles);
}

void hd_show_map_preview(int map) {
    std::vector<uint32_t> titles;
    show_page("map_previews.hdg", "menu_kaos_mode", map, titles);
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

// HD pixels up to the start of an original pixel, and the size with whole original pixels.
static int before(int x) {
    return (x % SCALE + SCALE) % SCALE;
}
static int whole(int size) {
    return (size + SCALE - 1) / SCALE * SCALE;
}

bool hd_draw_sprite(
    const DrawHandlerData_Units *original, bool mirrored, const unsigned char *team_palette,
    int x, int y, int clip_left, int clip_top, int clip_right, int clip_bottom
) {
    if (!enabled) return false;
    if (original_only && original->height > 1) return false;    // 1: a text, see hd_text_image()
    HdSprite *sprite = find_sprite(original, mirrored);
    if (!sprite) return false;

    int left = std::max(clip_left, 0), top = std::max(clip_top, 0);
    int right = std::min(clip_right, surface_width), bottom = std::min(clip_bottom, surface_height);
    int sx = (clip_left + x) * SCALE + sprite->x, sy = (clip_top + y) * SCALE + sprite->y;
    int x0 = std::max(sx, left * SCALE), x1 = std::min(sx + sprite->width, right * SCALE);
    int y0 = std::max(sy, top * SCALE), y1 = std::min(sy + sprite->height, bottom * SCALE);
    if (x0 >= x1 || y0 >= y1) return true;

    prepare_frame();
    Rect r = { x0 / SCALE, y0 / SCALE, (x1 - 1) / SCALE + 1 - x0 / SCALE, (y1 - 1) / SCALE + 1 - y0 / SCALE };
    move_surface(r);

    bool dark = dimmed && !packs[sprite->pack].menu;
    // the art is painted in the first player's colour; other players get theirs
    uint32_t painted = packs[sprite->pack].team_color, team = painted;
    if (team_palette) {
        // the game keeps palettes 256 byte aligned inside a larger allocation
        auto aligned = (const unsigned char *)(((uintptr_t)team_palette + 255) & ~(uintptr_t)255);
        team = palette_color(aligned[TEAM_COLOR_INDEX]);
        if (dark) team = (team & 0x7F7F7F) << 1;
    }
    int difference = 0;
    for (int c = 0; c < 24; c += 8) difference += std::abs((int)(team >> c & 255) - (int)(painted >> c & 255));
    uint64_t id = SPRITE << 60 | (uint64_t)sprite->number << 24;
    if (difference > 24) id |= 1ull << 56 | (team & 0xFEFEFE);    // the darkened palette has no more than this

    // the content begins and ends with a whole original pixel
    int before_x = before(sprite->x), before_y = before(sprite->y), ox = sx - before_x, oy = sy - before_y;
    int width = whole(before_x + sprite->width), height = whole(before_y + sprite->height);
    Picture &p = add_picture(id, -1, width, height, r.x, r.y, r.width, r.height);
    p.detailed = true;
    p.left = r.x * SCALE - ox;
    p.top = r.y * SCALE - oy;
    p.right = p.left + r.width * SCALE;
    p.bottom = p.top + r.height * SCALE;
    if (dark) p.red = p.green = p.blue = 127;
    return true;
}

static void load_sprite(uint64_t id, uint32_t *to) {
    HdSprite *sprite = hd_sprites[id >> 24 & 0xFFFFFF];
    if (!sprite || (sprite->pixels.empty() && !read_pixels(*sprite))) return;
    bool recolor = id >> 56 & 1;
    int team_r = id >> 16 & 255, team_g = id >> 8 & 255, team_b = id & 255;
    uint32_t painted = packs[sprite->pack].team_color;
    int painted_light = std::max(1, (int)((painted >> 16 & 255) * 2 + (painted >> 8 & 255) * 3 + (painted & 255)));
    int before_x = before(sprite->x), before_y = before(sprite->y);
    int width = whole(before_x + sprite->width);
    const unsigned char *in = sprite->pixels.data(), *m = in + sprite->width * sprite->height * 4;
    for (int y = 0; y < sprite->height; ++y) {
        uint32_t *out = to + (before_y + y) * width + before_x;
        for (int x = 0; x < sprite->width; ++x, in += 4, ++m) {
            int a = in[3], b = in[0], g = in[1], r = in[2];
            if (recolor && *m && a) {
                int light = r * 2 + g * 3 + b;
                r += (std::min(a, team_r * light / painted_light) - r) * *m / 255;
                g += (std::min(a, team_g * light / painted_light) - g) * *m / 255;
                b += (std::min(a, team_b * light / painted_light) - b) * *m / 255;
            }
            out[x] = (uint32_t)a << 24 | r << 16 | g << 8 | b;
        }
    }
    std::vector<unsigned char>().swap(sprite->pixels);
}

static void load_puff(int shape, uint32_t *out);
static void load_glow(uint32_t *out);
static void load_casing(int turn, uint32_t *out);

void hd_end_frame() {
    if (pictures.empty()) return;
    pages.resize(page_count);
    bool ok = gRenderer->DrawPictures(surface_width, surface_height, SCALE, pages, pictures, [](uint64_t id, uint32_t *out) {
        switch (id >> 60) {
        case SPRITE: load_sprite(id, out); break;
        case COVER_TILE: load_cover(id, out); break;
        case PUFF_SHAPE: load_puff(id & 255, out); break;
        case GLOW: load_glow(out); break;
        case CASING: load_casing(id & 255, out); break;
        }
    });
    if (!ok) {
        enabled = false;    // go on with the original art
        maps.clear();
    }
}

bool hd_is_enabled() {
    return enabled && !original_only;
}

void hd_show_original(bool original) {
    original_only = original;
}

bool hd_is_dimmed() {
    return dimmed;
}

static const int PUFF = 64, PUFF_SHAPES = 6;

// Round clouds with an irregular edge.
static const std::vector<unsigned char> &puff_shapes() {
    static std::vector<unsigned char> shapes;
    if (!shapes.empty()) return shapes;
    shapes.resize(PUFF * PUFF * PUFF_SHAPES);
    auto noise = [](int shape, float x, float y) {
        auto at = [shape](int x, int y) {
            uint32_t h = (uint32_t)(x * 374761393 + y * 668265263 + shape * 1274126177);
            h = (h ^ h >> 13) * 1103515245;
            return ((h ^ h >> 16) & 255) / 255.f;
        };
        int ix = (int)x, iy = (int)y;
        float fx = x - ix, fy = y - iy;
        fx *= fx * (3 - 2 * fx);
        fy *= fy * (3 - 2 * fy);
        float a = at(ix, iy) * (1 - fx) + at(ix + 1, iy) * fx, b = at(ix, iy + 1) * (1 - fx) + at(ix + 1, iy + 1) * fx;
        return a * (1 - fy) + b * fy;
    };
    for (int shape = 0; shape < PUFF_SHAPES; ++shape) {
        for (int y = 0; y < PUFF; ++y) {
            for (int x = 0; x < PUFF; ++x) {
                float dx = (x + .5f) * 2 / PUFF - 1, dy = (y + .5f) * 2 / PUFF - 1;
                float n = noise(shape, x / 14.f, y / 14.f) * .6f + noise(shape + 50, x / 6.f, y / 6.f) * .4f;
                float v = 1 - (dx * dx + dy * dy) - n * .55f;
                v = std::min(1.f, std::max(0.f, v * 1.6f));
                shapes[(shape * PUFF + y) * PUFF + x] = (unsigned char)(v * (2 - v) * 255);
            }
        }
    }
    return shapes;
}

static void load_puff(int shape, uint32_t *out) {
    const unsigned char *in = &puff_shapes()[shape * PUFF * PUFF];
    for (int i = 0; i < PUFF * PUFF; ++i) out[i] = in[i] * 0x01010101u;
}

static const int GLOW_SIZE = 128;

static void load_glow(uint32_t *out) {
    for (int y = 0; y < GLOW_SIZE; ++y) {
        for (int x = 0; x < GLOW_SIZE; ++x) {
            float dx = (x + .5f) * 2 / GLOW_SIZE - 1, dy = (y + .5f) * 2 / GLOW_SIZE - 1;
            float f = std::max(0.f, 1 - dx * dx - dy * dy);
            *out++ = (uint32_t)(f * f * f * 255) * 0x010101u;    // no alpha: it only adds
        }
    }
}

static const int CASING_SIZE = 32, CASING_TURNS = 32;

// A cylinder seen from the side: light along its upper half, a dark mouth at one end and a rim at the other.
static void load_casing(int turn, uint32_t *out) {
    float a = turn * 6.2831853f / CASING_TURNS, c = std::cos(a), s = std::sin(a);
    for (int y = 0; y < CASING_SIZE; ++y) {
        for (int x = 0; x < CASING_SIZE; ++x) {
            float dx = (x + .5f) * 2 / CASING_SIZE - 1, dy = (y + .5f) * 2 / CASING_SIZE - 1;
            float along = dx * c + dy * s, across = dy * c - dx * s;
            float radius = along < -.72f ? .36f : along > .45f ? .27f : .32f;    // rim, body, neck
            float edge = std::min(.92f - std::fabs(along), radius - std::fabs(across)) * CASING_SIZE / 2;
            float cover = std::min(1.f, std::max(0.f, edge + .5f));
            // the light comes from above whichever way the cartridge lies
            float up = (c < 0 ? across : -across) / radius;
            float light = .62f + .3f * up + .5f * std::max(0.f, 1 - std::fabs(up - .35f) * 4);
            if (along > .74f) light = .25f;
            if (along < -.62f && along > -.72f) light *= .55f;
            int v = (int)(std::min(1.f, std::max(.12f, light)) * cover * 255);
            *out++ = (uint32_t)(cover * 255) << 24 | v << 16 | v << 8 | v;
        }
    }
}

// Something round, on top of everything drawn so far.
static void add_round(uint64_t id, int size, float x, float y, float radius, uint32_t rgb, float strength) {
    int x0 = std::max((int)std::floor(x - radius), 0), x1 = std::min((int)std::ceil(x + radius), surface_width);
    int y0 = std::max((int)std::floor(y - radius), 0), y1 = std::min((int)std::ceil(y + radius), surface_height);
    int amount = std::min((int)(strength * 255), 255);
    if (x0 >= x1 || y0 >= y1 || amount < 3) return;
    prepare_frame();
    move_surface({ x0, y0, x1 - x0, y1 - y0 });
    Picture &p = add_picture(id, -1, size, size, x - radius, y - radius, radius * 2, radius * 2);
    p.red = (rgb >> 16 & 255) * amount / 255;
    p.green = (rgb >> 8 & 255) * amount / 255;
    p.blue = (rgb & 255) * amount / 255;
    p.alpha = amount;
}

void hd_draw_puff(float x, float y, float radius, int shape, unsigned int rgb, float strength) {
    if (dimmed) rgb = rgb >> 1 & 0x7F7F7F;
    add_round(PUFF_SHAPE << 60 | shape % PUFF_SHAPES, PUFF, x, y, radius, rgb, strength);
}

void hd_draw_glow(float x, float y, float radius, unsigned int rgb, float strength) {
    add_round(GLOW << 60, GLOW_SIZE, x, y, radius, rgb, dimmed ? strength / 2 : strength);
}

void hd_draw_casing(float x, float y, float length, float angle, unsigned int rgb, float strength) {
    if (dimmed) rgb = rgb >> 1 & 0x7F7F7F;
    int turn = (int)std::floor((angle - std::floor(angle)) * CASING_TURNS) % CASING_TURNS;
    add_round(CASING << 60 | turn, CASING_SIZE, x, y, length / 2, rgb, strength);
}

void hd_draw_picture(const DataMobdItem_stru0 *item, float x, float y, float scale, bool mirrored, float strength) {
    if (!enabled || original_only || !item || !item->sprt || !item->sprt->data) return;
    HdSprite *sprite = find_sprite(item->sprt->data, item->sprt->flags & 1);
    int amount = std::min(255, (int)(strength * 255));
    if (!sprite || scale <= 0 || amount < 3) return;
    int before_x = before(sprite->x), before_y = before(sprite->y);
    int full_width = whole(before_x + sprite->width), full_height = whole(before_y + sprite->height);
    float w = full_width * scale / SCALE, h = full_height * scale / SCALE;
    float left = ((sprite->x - before_x) / (float)SCALE - item->x_offset) * scale, top = y + ((sprite->y - before_y) / (float)SCALE - item->y_offset) * scale;
    left = mirrored ? x - left - w : x + left;
    int x0 = std::max((int)std::floor(left), 0), x1 = std::min((int)std::ceil(left + w), surface_width);
    int y0 = std::max((int)std::floor(top), 0), y1 = std::min((int)std::ceil(top + h), surface_height);
    if (x0 >= x1 || y0 >= y1) return;
    prepare_frame();
    move_surface({ x0, y0, x1 - x0, y1 - y0 });
    Picture &p = add_picture(SPRITE << 60 | (uint64_t)sprite->number << 24, -1, full_width, full_height, mirrored ? left + w : left, top, w, h);
    p.detailed = true;
    if (mirrored) {           // upside down and half a turn around the left edge
        p.angle = 180;
        p.flipped = true;
    }
    p.red = p.green = p.blue = dimmed ? amount / 2 : amount;
    p.alpha = amount;
}

static HdSprite *find_jet(int frame) {
    struct { DrawHandlerData_Units head; unsigned char text[32]; } key;    // named like a text, see hd_text_image()
    memset(&key, 0, sizeof(key));
    key.head.width = 32;
    key.head.height = 1;
    snprintf((char *)key.head.sprite_data, 32, "#jet_%02d", frame);
    return find_sprite(&key.head, false);
}

bool hd_has_jet() {
    return hd_is_enabled() && find_jet(0);
}

void hd_draw_jet(float x, float y, float length, float width, float angle, int frame, float from, float strength) {
    HdSprite *sprite = find_jet(frame % HD_JET_FRAMES);
    if (!sprite || length < 1 || from >= 1 || strength <= 0) return;
    static const int PARTS = 10;        // the end that has left the nozzle fades out
    float c = std::cos(angle), s = std::sin(angle), start = length * from, reach = std::fabs(s) * width / 2 + 1, high = std::fabs(c) * width / 2 + 1;
    float ax = x + c * start, ay = y + s * start, bx = x + c * length, by = y + s * length;
    int x0 = std::max((int)std::floor(std::min(ax, bx) - reach), 0), x1 = std::min((int)std::ceil(std::max(ax, bx) + reach), surface_width);
    int y0 = std::max((int)std::floor(std::min(ay, by) - high), 0), y1 = std::min((int)std::ceil(std::max(ay, by) + high), surface_height);
    if (x0 >= x1 || y0 >= y1) return;
    prepare_frame();
    move_surface({ x0, y0, x1 - x0, y1 - y0 });

    int before_x = before(sprite->x), before_y = before(sprite->y);
    int full_width = whole(before_x + sprite->width), full_height = whole(before_y + sprite->height);
    uint64_t id = SPRITE << 60 | (uint64_t)sprite->number << 24;
    auto part = [&](float a, float b, float alpha) {
        int left = (int)(a * full_width) / SCALE * SCALE, right = (int)(b * full_width) / SCALE * SCALE;
        int amount = std::min(255, (int)(alpha * strength * 255));
        if (left >= right || amount < 3) return;
        float at = length * left / full_width;
        Picture &p = add_picture(id, -1, full_width, full_height, x + c * at, y + s * at - width / 2, length * (right - left) / full_width, width);
        p.detailed = true;
        p.left = left;
        p.right = right;
        p.angle = angle * 57.29578f;
        p.flipped = c < 0;      // the smoke rises
        p.red = p.green = p.blue = dimmed ? amount / 2 : amount;
        p.alpha = amount;
    };
    float fade = from > .001f ? std::min(.3f, 1 - from) : 0;
    for (int i = 0; i < PARTS && fade > 0; ++i) part(from + fade * i / PARTS, from + fade * (i + 1) / PARTS, (i + .5f) / PARTS);
    part(from + fade, 1, 1);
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

MobdSprtImage *hd_gun_image(int unit, const MobdSprtImage *original) {
    if (!original || !hd_is_enabled()) return nullptr;
    char name[32];
    snprintf(name, sizeof(name), "#gun_%02d_%08x%d", unit, (unsigned int)hash_pixels(original->data), (int)(original->flags & 1));
    return hd_text_image(name, original);
}

const std::vector<std::string> *hd_translation(const std::string &key) {
    static std::map<std::string, std::vector<std::string>> texts;
    static bool read = false;
    if (!loaded) load_packs();
    if (!read) {
        read = true;
        bool glyphs = false;
        for (auto &pack : packs) glyphs = glyphs || pack.path.find("/menu_glyphs.hds") != std::string::npos;
        FILE *file = glyphs ? fopen((std::string(game_data_installation_dir) + "/HD/briefings.txt").c_str(), "rb") : nullptr;
        if (file) {
            char buffer[512];
            std::vector<std::string> *lines = nullptr;
            while (fgets(buffer, sizeof(buffer), file)) {
                std::string line(buffer, strcspn(buffer, "\r\n"));
                if (line.size() > 2 && line[0] == '[' && line.back() == ']') {
                    lines = &texts[line.substr(1, line.size() - 2)];
                } else if (lines) {
                    lines->push_back(line);
                }
            }
            fclose(file);
            for (auto &text : texts) {
                while (!text.second.empty() && text.second.back().empty()) text.second.pop_back();
            }
        }
    }
    auto found = texts.find(key);
    return found == texts.end() || found->second.empty() ? nullptr : &found->second;
}

void hd_write_line(RenderString *string, int row, int x, int y, const std::string &text, int limit) {
    auto cell = string->pstru8;
    auto space = string->mobd_font__see_sub405A60->_[33]->sprt;
    for (int i = string->field_C * (row + 1) + 1; i > 0 && cell; --i) cell = cell->next;    // after the border
    size_t at = 0;
    for (int i = 0; i < string->field_C - 2 && cell; ++i, cell = cell->next) {
        MobdSprtImage *image = nullptr;
        int width = 0;
        while (!image && at < text.size() && limit > 0) {
            size_t end = at + 1;
            while (end < text.size() && (text[end] & 0xC0) == 0x80) ++end;    // the other bytes of the character
            width = end - at > 1 ? 14 : 7;
            if (text[at] == ' ') x += width;
            else image = hd_text_image(("@" + text.substr(at, end - at)).c_str(), space);
            at = end;
            --limit;
        }
        cell->drawjob->job_details.image = image ? image : space;
        cell->drawjob->job_details.x = x;
        cell->drawjob->job_details.y = y;
        if (image) x += width;
    }
}

const char *hd_word(const char *english) {
    static std::map<std::string, std::string> words;
    static bool read = false;
    if (!read) {
        read = true;
        if (auto lines = hd_translation("words")) {
            for (auto &line : *lines) {
                size_t equals = line.find('=');
                if (equals != std::string::npos) words[line.substr(0, equals)] = line.substr(equals + 1);
            }
        }
    }
    auto found = words.find(english);
    if (found != words.end()) return found->second.c_str();
    const char *price = strstr(english, " $");
    if (price && (found = words.find(std::string(english, price))) != words.end()) {
        std::string whole = found->second + price;
        return (words[english] = whole).c_str();
    }
    return english;
}

RenderString *hd_text_box(const char *text, int x, int y, bool right, int z_index) {
    text = hd_word(text);
    int width = 0;
    bool chinese = false;
    for (auto p = text; *p; ++p) {
        if ((*p & 0xC0) == 0x80) continue;
        chinese = chinese || (*p & 0x80);
        width += *p & 0x80 ? 14 : 7;
    }
    if (!chinese || !hd_translation("words")) return nullptr;
    int columns = (width + 7) / 8 + 3;
    x -= right ? 8 * columns : 4 * columns;
    RenderString *box = render_string_create(
        0, currently_running_lvl_mobd[MOBD_FONT_27].items, x, y, columns, 5, z_index, 8, 8);
    if (box) {
        // Two rows are the black background. The third is drawn after them and holds the text, so the rest moves up.
        auto cell = box->pstru8;
        for (int i = 0; i < 5 * columns && cell; ++i, cell = cell->next) {
            if (i >= 3 * columns) cell->drawjob->job_details.y -= 8;
        }
        hd_write_line(box, 2, x + (8 * columns - width) / 2, y + 9, text);
    }
    return box;
}

void hd_prepare_main_menu() {
    if (!loaded) load_packs();
    for (auto &pack : packs) {
        if (pack.path.find("/menu.hds") == std::string::npos) continue;
        // the pictures of a plate, normal and pressed; its box only began at x = 20
        for (int i : { 4, 7 }) {
            auto frame = currently_running_lvl_mobd[MOBD_79].items->_[i];
            if (!frame || !frame->ptr_10 || !frame->ptr_10->pstru0) continue;    // no box to widen
            frame->ptr_10->pstru0->x = 3 * 256;
        }
    }
}
