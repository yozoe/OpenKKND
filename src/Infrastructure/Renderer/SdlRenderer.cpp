#include "src/Infrastructure/Renderer/SdlRenderer.h"

using Infrastructure::SdlRenderer;

#include "src/Infrastructure/Renderer/RendererConfigFactory.h"

using Infrastructure::RendererConfigFactory;



bool SdlRenderer::Initialize() {
    renderer = SDL_CreateRenderer(
        (SDL_Window *)config->window->GetApiHandle(),
        -1,
        SDL_RENDERER_ACCELERATED
    );

    if (renderer == nullptr) {
        log->Info("SdlRenderer::Initialize: %s", SDL_GetError());
        return false;
    }

    if (config->fullscreen) {
        config->window->SetFullscreen();
        config = RendererConfigFactory().Create(
            config->renderer,
            config->window,
            config->window->GetWidth(),
            config->window->GetHeight(),
            config->fullscreen,
            config->stretch
        );
    } else {
#ifndef __EMSCRIPTEN__    // there the page decides
        config->window->SetWidth(config->width);
        config->window->SetHeight(config->height);
#endif
    }

    return true;
}

void SdlRenderer::ClearTarget(int r, int g, int b) {
    SDL_SetRenderDrawColor(renderer, r, g, b, 255);
    unsigned short cw = 0;
#ifdef _MSC_VER
    __asm { fnstcw cw }
    __asm { fnclex }
#elif defined(__i386__) || defined(__x86_64__)
    __asm__ __volatile__ ("fnstcw %0" : "=m" (cw) : : "memory");
    __asm__ __volatile__ ("fnclex" : : : "memory");
#endif
    unsigned short safe_cw = (cw & 0xFFC0) | 0x003F;
#ifdef _MSC_VER
    __asm { fldcw safe_cw }
    SDL_RenderClear(renderer);
    __asm { fldcw cw }
#elif defined(__i386__) || defined(__x86_64__)
    __asm__ __volatile__ ("fldcw %0" : : "m" (safe_cw) : "memory");
    SDL_RenderClear(renderer);
    __asm__ __volatile__ ("fldcw %0" : : "m" (cw) : "memory");
#else
    SDL_RenderClear(renderer);
#endif
}

void SdlRenderer::Present() {
    SDL_RenderPresent(renderer);
}

SDL_Rect SdlRenderer::GetImageRect(int imageWidth, int imageHeight) const {
    int windowWidth, windowHeight;
    SDL_GetRendererOutputSize(renderer, &windowWidth, &windowHeight);
    if (config->stretch) {
        return { 0, 0, windowWidth, windowHeight };
    }
    return { windowWidth / 2 - imageWidth / 2, windowHeight / 2 - imageHeight / 2, imageWidth, imageHeight };
}

bool SdlRenderer::DrawGround(
    int width, int height, int chunkSize, int scale, bool dimmed,
    const std::vector<GroundChunk> &chunks,
    const std::function<void(int id, int size, uint32_t *argb)> &load
) {
    static const size_t MAX_TEXTURES = 72;

    SDL_Rect image = GetImageRect(width, height);
    float scaleX = (float)image.w / width, scaleY = (float)image.h / height;
    // half the resolution when the window is small, or the ground would flicker while scrolling
    int size = chunkSize * (scaleX * 2 <= scale ? scale / 2 : scale);
    std::vector<uint32_t> pixels;
    ++groundFrame;
    SDL_RenderSetClipRect(renderer, &image);
    bool ok = true;
    for (auto &chunk : chunks) {
        GroundTexture &t = groundTextures[chunk.id];
        if (t.texture && t.size != size) {
            SDL_DestroyTexture(t.texture);
            t.texture = nullptr;
        }
        if (!t.texture) {
            t.size = size;
            t.texture = SDL_CreateTexture(
                renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STATIC, size, size
            );
            if (!t.texture) {
                log->Info("SdlRenderer::DrawGround: Creating texture failed: %s", SDL_GetError());
                groundTextures.erase(chunk.id);
                ok = false;
                break;
            }
            pixels.resize(size * size);
            load(chunk.id, size, pixels.data());
            SDL_UpdateTexture(t.texture, nullptr, pixels.data(), size * 4);
            SDL_SetTextureBlendMode(t.texture, SDL_BLENDMODE_NONE);
#if SDL_VERSION_ATLEAST(2, 0, 12)
            SDL_SetTextureScaleMode(t.texture, SDL_ScaleModeLinear);
#endif
        }
        t.lastUsed = groundFrame;
        Uint8 light = dimmed ? 127 : 255;
        SDL_SetTextureColorMod(t.texture, light, light, light);
        SDL_FRect dst = {
            image.x + chunk.x * scaleX, image.y + chunk.y * scaleY, chunkSize * scaleX, chunkSize * scaleY
        };
        SDL_RenderCopyF(renderer, t.texture, nullptr, &dst);
    }
    SDL_RenderSetClipRect(renderer, nullptr);

    while (groundTextures.size() > MAX_TEXTURES) {
        auto oldest = groundTextures.begin();
        for (auto i = groundTextures.begin(); i != groundTextures.end(); ++i) {
            if (i->second.lastUsed < oldest->second.lastUsed) oldest = i;
        }
        if (oldest->second.lastUsed == groundFrame) break;
        SDL_DestroyTexture(oldest->second.texture);
        groundTextures.erase(oldest);
    }
    return ok;
}

bool SdlRenderer::DrawDetails(
    int width, int height, int scale, const void *argb, const std::vector<DetailRect> &rects
) {
    int textureWidth = width * scale, textureHeight = height * scale;
    if (detailWidth != textureWidth || detailHeight != textureHeight) {
        if (detailTexture) SDL_DestroyTexture(detailTexture);
        detailTexture = SDL_CreateTexture(
            renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STATIC, textureWidth, textureHeight
        );
        if (detailTexture == nullptr) {
            log->Info("SdlRenderer::DrawDetails: Creating texture failed: %s", SDL_GetError());
            detailWidth = detailHeight = 0;
            return false;
        }
        detailWidth = textureWidth;
        detailHeight = textureHeight;
        auto premultiplied = SDL_ComposeCustomBlendMode(
            SDL_BLENDFACTOR_ONE, SDL_BLENDFACTOR_ONE_MINUS_SRC_ALPHA, SDL_BLENDOPERATION_ADD,
            SDL_BLENDFACTOR_ONE, SDL_BLENDFACTOR_ONE_MINUS_SRC_ALPHA, SDL_BLENDOPERATION_ADD
        );
        if (SDL_SetTextureBlendMode(detailTexture, premultiplied) != 0) {
            log->Info("SdlRenderer::DrawDetails: No premultiplied alpha: %s", SDL_GetError());
            SDL_DestroyTexture(detailTexture);
            detailTexture = nullptr;
            detailWidth = detailHeight = 0;
            return false;
        }
#if SDL_VERSION_ATLEAST(2, 0, 12)
        SDL_SetTextureScaleMode(detailTexture, SDL_ScaleModeLinear);
#endif
    }

    for (auto &r : rects) {
        SDL_Rect part = { r.x * scale, r.y * scale, r.width * scale, r.height * scale };
        auto pixels = (const Uint32 *)argb + part.y * textureWidth + part.x;
        SDL_UpdateTexture(detailTexture, &part, pixels, textureWidth * 4);
    }

    SDL_Rect image = GetImageRect(width, height);
    float scaleX = (float)image.w / width, scaleY = (float)image.h / height;
    // every pixel once, or shadows would get darker where rects overlap
    std::vector<SDL_Rect> parts;
    for (auto &r : rects) {
        // the outermost pixels are only there for smooth scaling, except along the image border
        int left = r.x == 0 ? 0 : r.x + 1, top = r.y == 0 ? 0 : r.y + 1;
        int right = r.x + r.width == width ? width : r.x + r.width - 1;
        int bottom = r.y + r.height == height ? height : r.y + r.height - 1;
        std::vector<SDL_Rect> rest = { { left, top, right - left, bottom - top } };
        size_t earlier = parts.size();
        for (size_t i = 0; i < earlier && !rest.empty(); ++i) {
            std::vector<SDL_Rect> next;
            for (auto &a : rest) {
                SDL_Rect both;
                if (!SDL_IntersectRect(&a, &parts[i], &both)) {
                    next.push_back(a);
                    continue;
                }
                int below = both.y + both.h, beside = both.x + both.w;
                if (both.y > a.y) next.push_back({ a.x, a.y, a.w, both.y - a.y });
                if (below < a.y + a.h) next.push_back({ a.x, below, a.w, a.y + a.h - below });
                if (both.x > a.x) next.push_back({ a.x, both.y, both.x - a.x, both.h });
                if (beside < a.x + a.w) next.push_back({ beside, both.y, a.x + a.w - beside, both.h });
            }
            rest.swap(next);
        }
        parts.insert(parts.end(), rest.begin(), rest.end());
    }
    for (auto &part : parts) {
        SDL_Rect src = { part.x * scale, part.y * scale, part.w * scale, part.h * scale };
        SDL_FRect dst = {
            image.x + part.x * scaleX, image.y + part.y * scaleY, part.w * scaleX, part.h * scaleY
        };
        SDL_RenderCopyF(renderer, detailTexture, &src, &dst);
    }
    return true;
}

void SdlRenderer::DrawImageCentered(int imageWidth, int imageHeight, const void *imagePixels) {
    auto surface = SDL_CreateRGBSurfaceFrom(
        (void *)imagePixels, imageWidth, imageHeight, 32, 4 * imageWidth,
        0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000
    );

    if (surface == nullptr) {
        log->Info("SdlRenderer::DrawImageCentered: Creating surface failed: %s", SDL_GetError());
    } else {
        auto texture = SDL_CreateTextureFromSurface(renderer, surface);
        SDL_FreeSurface(surface);
        if (texture == nullptr) {
            log->Info("SdlRenderer::DrawImageCentered: Creating texture failed: %s", SDL_GetError());
        } else {
            SDL_Rect dstRect = GetImageRect(imageWidth, imageHeight);
            SDL_RenderCopy(renderer, texture, nullptr, &dstRect);

            SDL_DestroyTexture(texture);
        }
    }
}