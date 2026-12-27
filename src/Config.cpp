#include "src/Config.h"
#include <cstdio>
#include <cstring>

int Config::vga_width = 640;
int Config::vga_height = 480;
#ifdef __EMSCRIPTEN__
bool Config::vga_fullscreen = false;    // the page does it
#else
bool Config::vga_fullscreen = true;
#endif
bool Config::vga_stretch = true;
bool Config::only_middle = true;
bool Config::has_resolution = false;

void Config::load(const char *directory) {
    char path[512];
    snprintf(path, sizeof(path), "%s/config.txt", directory);

    FILE *f = fopen(path, "r");
    if (!f) {
        return;
    }

    char line[256];
    while (fgets(line, sizeof(line), f)) {
        if (line[0] == '#' || line[0] == '\n' || line[0] == '\r') {
            continue;
        }

        char key[128] = {0};
        int value = 0;
        if (sscanf(line, " %127[^=]= %d", key, &value) == 2) {
            if (strcmp(key, "vga_resolution_width") == 0 && value > 0) {
                vga_width = value;
                has_resolution = true;
            } else if (strcmp(key, "vga_resolution_height") == 0 && value > 0) {
                vga_height = value;
                has_resolution = true;
            } else if (strcmp(key, "vga_fullscreen") == 0) {
                vga_fullscreen = value != 0;
            } else if (strcmp(key, "vga_stretch") == 0) {
                vga_stretch = value != 0;
            }
        }
    }

    fclose(f);
}

void Config::fit_display(int display_width, int display_height) {
    if (has_resolution || display_width <= 0 || display_height <= 0) {
        return;
    }
    // menus and videos are 640x480; beyond 1280 the view gets wider than small maps
    int width = ((int)((480LL * display_width + display_height / 2) / display_height) + 1) & ~1;
    vga_width = width < 640 ? 640 : width > 1280 ? 1280 : width;
    vga_height = 480;
}
