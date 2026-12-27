#pragma once

class Config {
public:
    static int vga_width;
    static int vga_height;
    static bool vga_fullscreen;
    static bool vga_stretch;

    // The menus, videos and briefings are 480 lines high and in the middle of the picture. While they are shown, a picture with
    // more lines is enlarged until they fill the window; false during a mission.
    static bool only_middle;

    static void load(const char *directory);

    // Without a resolution in config.txt: 480 lines, as wide as the display's shape allows
    static void fit_display(int display_width, int display_height);

private:
    static bool has_resolution;
};

// Where in a window the picture of the game is: as large as possible without distortion, centered. With Config::only_middle
// it can be larger than the window.
struct ImageArea {
    int x, y, width, height;

    ImageArea(int window_width, int window_height, int image_width, int image_height) {
        int middle_width = image_width, middle_height = image_height;
        if (Config::only_middle && image_width >= 640 && image_height > 480) {
            // backgrounds in HD are up to 1280 wide
            middle_height = 480;
            middle_width = (int)(480LL * window_width / (window_height > 0 ? window_height : 1));
            if (middle_width > 1280) middle_width = 1280;
            if (middle_width > image_width) middle_width = image_width;
            if (middle_width < 640) middle_width = 640;
        }
        width = window_width;
        height = (int)((long long)window_width * middle_height / middle_width);
        if (height > window_height) {
            height = window_height;
            width = (int)((long long)window_height * middle_width / middle_height);
        }
        width = (int)((long long)width * image_width / middle_width);
        height = (int)((long long)height * image_height / middle_height);
        if (width < 1) width = 1;
        if (height < 1) height = 1;
        x = (window_width - width) / 2;
        y = (window_height - height) / 2;
    }
};
