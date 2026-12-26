#pragma once

#include <cstdint>
#include <functional>
#include <memory>
#include <vector>

#include "src/Infrastructure/Renderer/RendererConfig.h"

namespace Infrastructure {
    struct DetailRect {
        int x, y, width, height;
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

        // Draws parts of a scale times larger version of the image drawn by DrawImageCentered on
        // top of it, with premultiplied alpha. Rects are in pixels of that image. Returns false if
        // it is not possible.
        virtual bool DrawDetails(
            int width, int height, int scale, const void *argb, const std::vector<DetailRect> &rects
        ) = 0;
    };
};
