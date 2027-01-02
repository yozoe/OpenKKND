#pragma once

#include <cstdint>
#include <functional>
#include <memory>
#include <vector>

#include "src/Infrastructure/Renderer/RendererConfig.h"

namespace Infrastructure {
    // A picture drawn by the graphics card, with premultiplied alpha.
    struct Picture {
        uint64_t id;             // the same id always has the same content; not used with a page
        int page;                // its content is in this page, -1: load(id) gives it
        int width, height;       // of the whole content
        bool detailed;           // content for the full scale: may be kept at half the size, if the window is small
        int left, top, right, bottom;    // the part to draw, in pixels of the content
        float x, y, w, h;        // where, in pixels of the image
        uint8_t red, green, blue, alpha;    // the content is multiplied with this
        float angle = 0;         // turned clockwise by this, in degrees, around the middle of its left edge
        bool flipped = false;    // upside down, before it is turned
    };

    // Content that is only valid for one frame.
    struct PicturePage {
        std::vector<uint32_t> argb;
        int width, height;
        int rows;                // the others are not used
        bool smooth;
    };

    struct GroundChunk {
        int id;      // the same id always has the same content
        int x, y;    // in pixels of the image, may be outside of it
    };

    class Renderer {
    public:
        inline Renderer(std::shared_ptr<const RendererConfig> config) {}
        virtual ~Renderer() {}

        virtual bool Initialize() = 0;
        virtual void ClearTarget(int r, int g, int b) = 0;
        virtual void Present() = 0;
        virtual void DrawImageCentered(int width, int height, const void *argb) = 0;

        // Draws square pieces of the ground below the image, which has to be transparent there.
        // load(id, size, argb) fills a piece with size x size pixels; it is only called for
        // pieces that have not been shown recently. Returns false if it is not possible.
        virtual bool DrawGround(
            int width, int height, int chunkSize, int scale, bool dimmed,
            const std::vector<GroundChunk> &chunks,
            const std::function<void(int id, int size, uint32_t *argb)> &load
        ) = 0;

        // Draws pictures in their order. load(id, argb) fills width x height pixels; it is only called for
        // pictures that have not been shown recently. Returns false if it is not possible.
        virtual bool DrawPictures(
            int width, int height, int scale,
            const std::vector<PicturePage> &pages, const std::vector<Picture> &pictures,
            const std::function<void(uint64_t id, uint32_t *argb)> &load
        ) = 0;
    };
};
