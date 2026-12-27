#pragma once

class Config {
public:
    static int vga_width;
    static int vga_height;
    static bool vga_fullscreen;
    static bool vga_stretch;

    static void load(const char *directory);

    // Without a resolution in config.txt: 480 lines, as wide as the display's shape allows
    static void fit_display(int display_width, int display_height);

private:
    static bool has_resolution;
};

// The part of a window that shows the game: as large as possible without distortion, centered.
struct ImageArea {
    int x, y, width, height;

    ImageArea(int window_width, int window_height, int image_width, int image_height) {
        width = window_width;
        height = (int)((long long)window_width * image_height / image_width);
        if (height > window_height) {
            height = window_height;
            width = (int)((long long)window_height * image_width / image_height);
        }
        if (width < 1) width = 1;
        if (height < 1) height = 1;
        x = (window_width - width) / 2;
        y = (window_height - height) / 2;
    }
};
