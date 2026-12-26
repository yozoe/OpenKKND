#pragma once

#include <map>

#include <SDL2/SDL.h>

#include "src/Infrastructure/DependencyInjection.h"

#include "src/Infrastructure/Renderer/Renderer.h"

namespace Infrastructure {
    class SdlRenderer : public Renderer {
    public:
        inline SdlRenderer(std::shared_ptr<const RendererConfig> config) : Renderer(config) {
            this->config = config;
            this->log = InfrastructureDependencies::Resolve<Log>();
        }

        virtual bool Initialize() override;
        virtual void ClearTarget(int r, int g, int b) override;
        virtual void Present() override;
        virtual void DrawImageCentered(int width, int height, const void *argb) override;
        virtual bool DrawGround(
            int width, int height, int chunkSize, int scale, bool dimmed,
            const std::vector<GroundChunk> &chunks,
            const std::function<void(int id, int size, uint32_t *argb)> &load
        ) override;
        virtual bool DrawDetails(
            int width, int height, int scale, const void *argb, const std::vector<DetailRect> &rects
        ) override;

    private:
        SDL_Rect GetImageRect(int imageWidth, int imageHeight) const;

        std::shared_ptr<const RendererConfig> config = nullptr;
        std::shared_ptr<Log> log = nullptr;

        SDL_Renderer *renderer = nullptr;
        struct GroundTexture {
            SDL_Texture *texture;
            int size;
            unsigned int lastUsed;
        };
        std::map<int, GroundTexture> groundTextures;
        unsigned int groundFrame = 0;

        SDL_Texture *detailTexture = nullptr;
        int detailWidth = 0;
        int detailHeight = 0;
    };
};
