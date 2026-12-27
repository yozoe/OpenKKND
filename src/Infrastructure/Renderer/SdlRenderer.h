#pragma once

#include <list>
#include <map>
#include <unordered_map>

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
        virtual bool DrawPictures(
            int width, int height, int scale,
            const std::vector<PicturePage> &pages, const std::vector<Picture> &pictures,
            const std::function<void(uint64_t id, uint32_t *argb)> &load
        ) override;

    private:
        SDL_Rect GetImageRect(int imageWidth, int imageHeight) const;
        void ClipTo(const SDL_Rect &image);
        SDL_Texture *CreatePictureTexture(int width, int height, bool smooth);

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

        struct PictureTexture {
            SDL_Texture *texture;
            int width, height;
            unsigned int lastUsed;
            std::list<uint64_t>::iterator order;
        };
        std::unordered_map<uint64_t, PictureTexture> pictureTextures;
        std::list<uint64_t> pictureOrder;    // the last used first
        size_t pictureBytes = 0;
        unsigned int pictureFrame = 0;

        struct PageTexture {
            SDL_Texture *texture;
            int width, height;
            bool smooth;
        };
        std::vector<PageTexture> pageTextures;
    };
};
