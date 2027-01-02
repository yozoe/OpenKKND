#include "src/Infrastructure/Renderer/SdlRenderer.h"

using Infrastructure::SdlRenderer;

#include "src/Config.h"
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
        ImageArea area(windowWidth, windowHeight, imageWidth, imageHeight);
        return { area.x, area.y, area.width, area.height };
    }
    return { windowWidth / 2 - imageWidth / 2, windowHeight / 2 - imageHeight / 2, imageWidth, imageHeight };
}

void SdlRenderer::ClipTo(const SDL_Rect &image) {
    SDL_Rect window = { 0, 0, 0, 0 }, visible;
    SDL_GetRendererOutputSize(renderer, &window.w, &window.h);
    SDL_IntersectRect(&image, &window, &visible);    // the image can be larger than the window
    SDL_RenderSetClipRect(renderer, &visible);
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
    ClipTo(image);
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

SDL_Texture *SdlRenderer::CreatePictureTexture(int width, int height, bool smooth) {
    auto texture = SDL_CreateTexture(
        renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STATIC, width, height
    );
    if (texture == nullptr) {
        log->Info("SdlRenderer::CreatePictureTexture: %d x %d: %s", width, height, SDL_GetError());
        return nullptr;
    }
    auto premultiplied = SDL_ComposeCustomBlendMode(
        SDL_BLENDFACTOR_ONE, SDL_BLENDFACTOR_ONE_MINUS_SRC_ALPHA, SDL_BLENDOPERATION_ADD,
        SDL_BLENDFACTOR_ONE, SDL_BLENDFACTOR_ONE_MINUS_SRC_ALPHA, SDL_BLENDOPERATION_ADD
    );
    if (SDL_SetTextureBlendMode(texture, premultiplied) != 0) {
        log->Info("SdlRenderer::CreatePictureTexture: No premultiplied alpha: %s", SDL_GetError());
        SDL_DestroyTexture(texture);
        return nullptr;
    }
#if SDL_VERSION_ATLEAST(2, 0, 12)
    SDL_SetTextureScaleMode(texture, smooth ? SDL_ScaleModeLinear : SDL_ScaleModeNearest);
#endif
    return texture;
}

bool SdlRenderer::DrawPictures(
    int width, int height, int scale,
    const std::vector<PicturePage> &pages, const std::vector<Picture> &pictures,
    const std::function<void(uint64_t id, uint32_t *argb)> &load
) {
    static const size_t MAX_BYTES = 160 << 20;

    SDL_Rect image = GetImageRect(width, height);
    float scaleX = (float)image.w / width, scaleY = (float)image.h / height;
    bool reduced = scaleX * 2 <= scale;
    ++pictureFrame;

    for (size_t i = 0; i < pages.size(); ++i) {
        const PicturePage &page = pages[i];
        if (i == pageTextures.size()) pageTextures.push_back({ nullptr, 0, 0, false });
        PageTexture &t = pageTextures[i];
        if (t.texture && (t.width != page.width || t.height != page.height || t.smooth != page.smooth)) {
            SDL_DestroyTexture(t.texture);
            t.texture = nullptr;
        }
        if (!t.texture) {
            t = { CreatePictureTexture(page.width, page.height, page.smooth), page.width, page.height, page.smooth };
            if (!t.texture) return false;
        }
        if (page.rows > 0) {
            SDL_Rect used = { 0, 0, page.width, page.rows };
            SDL_UpdateTexture(t.texture, &used, page.argb.data(), page.width * 4);
        }
    }

    std::vector<uint32_t> pixels;
    ClipTo(image);
    bool ok = true;
    for (auto &p : pictures) {
        SDL_Texture *texture;
        int step = 1;
        if (p.page >= 0) {
            texture = pageTextures[p.page].texture;
        } else {
            step = reduced && p.detailed ? 2 : 1;
            int w = p.width / step, h = p.height / step;
            auto found = pictureTextures.find(p.id);
            if (found != pictureTextures.end() && (found->second.width != w || found->second.height != h)) {
                // the window has another size now
                pictureBytes -= (size_t)found->second.width * found->second.height * 4;
                SDL_DestroyTexture(found->second.texture);
                pictureOrder.erase(found->second.order);
                pictureTextures.erase(found);
                found = pictureTextures.end();
            }
            if (found == pictureTextures.end()) {
                texture = CreatePictureTexture(w, h, true);
                if (!texture) {
                    ok = false;
                    break;
                }
                pixels.assign((size_t)p.width * p.height, 0);
                load(p.id, pixels.data());
                if (step == 2) {
                    for (int y = 0; y < h; ++y) {
                        const uint32_t *in = &pixels[(size_t)y * 2 * p.width];
                        for (int x = 0; x < w; ++x, in += 2) {
                            uint32_t a = in[0], b = in[1], c = in[p.width], d = in[p.width + 1], sum = 0;
                            for (int k = 0; k < 32; k += 8) {
                                sum |= ((a >> k & 255) + (b >> k & 255) + (c >> k & 255) + (d >> k & 255) + 2) / 4 << k;
                            }
                            pixels[(size_t)y * w + x] = sum;
                        }
                    }
                }
                SDL_UpdateTexture(texture, nullptr, pixels.data(), w * 4);
                pictureOrder.push_front(p.id);
                pictureTextures[p.id] = { texture, w, h, pictureFrame, pictureOrder.begin() };
                pictureBytes += (size_t)w * h * 4;
            } else {
                PictureTexture &t = found->second;
                texture = t.texture;
                if (t.lastUsed != pictureFrame) {
                    t.lastUsed = pictureFrame;
                    pictureOrder.splice(pictureOrder.begin(), pictureOrder, t.order);
                }
            }
        }
        SDL_SetTextureColorMod(texture, p.red, p.green, p.blue);
        SDL_SetTextureAlphaMod(texture, p.alpha);
        SDL_Rect src = { p.left / step, p.top / step, (p.right - p.left) / step, (p.bottom - p.top) / step };
        SDL_FRect dst = { image.x + p.x * scaleX, image.y + p.y * scaleY, p.w * scaleX, p.h * scaleY };
        if (p.angle != 0 || p.flipped) {
            SDL_FPoint pivot = { 0, dst.h / 2 };
            SDL_RenderCopyExF(renderer, texture, &src, &dst, p.angle, &pivot, p.flipped ? SDL_FLIP_VERTICAL : SDL_FLIP_NONE);
        } else {
            SDL_RenderCopyF(renderer, texture, &src, &dst);
        }
    }
    SDL_RenderSetClipRect(renderer, nullptr);

    while (pictureBytes > MAX_BYTES) {
        auto oldest = pictureTextures.find(pictureOrder.back());
        if (oldest->second.lastUsed == pictureFrame) break;
        pictureBytes -= (size_t)oldest->second.width * oldest->second.height * 4;
        SDL_DestroyTexture(oldest->second.texture);
        pictureTextures.erase(oldest);
        pictureOrder.pop_back();
    }
    return ok;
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