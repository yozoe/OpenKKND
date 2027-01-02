# OpenKKND (HD support)
Krush Kill 'N Destroy Xtreme remake based on original exe decompilation.
All features are working except multiplayer which is not tested.

- `master` branch — original game
- `hd_resolution` branch — HD resolution supported game

## Windows Install (Pre-built Release)

Download the latest Winx86_64 release from https://github.com/kresimirv/OpenKKND/releases and extract it to your KKND Xtreme folder.

Edit `config.txt` in the game directory to set your desired resolution (see [Configuration](#configuration)).

## Linux Install (Pre-built Release)

Download the latest `OpenKKND_Linux_x86_64_v*.AppImage` from Releases.

Make executable and run:

```sh
chmod +x OpenKKND_Linux_x86_64_v*.AppImage
OPENKKND_DATA_DIR=/path/to/KKND ./OpenKKND_Linux_x86_64_v*.AppImage
```

Set `OPENKKND_DATA_DIR` to your KKnD installation folder containing `FMV/` and `LEVELS/` directories.

Edit `config.txt` in that same folder (if folder or file doesn't exist, create them) to set your desired resolution (see [Configuration](#configuration)).

No dependencies needed — everything is bundled inside the AppImage.

## Screenshots

![Main Menu](screenshots/main_menu.png)
![Gameplay](screenshots/gameplay.png)

# HD Resolution

### 🖥️ Supported Resolutions

The engine now supports any custom resolution.


### Configuration
Create `config.txt` in the game folder (same directory as `OpenKKND` executable) with any of the following options:

| Option | Description |
|---|---|
| `vga_resolution_width` | Resolution width |
| `vga_resolution_height` | Resolution height |
| `vga_fullscreen` | Fullscreen mode (1 = fullscreen, the default, 0 = window mode); Alt+Enter changes it while playing |
| `vga_stretch` | Enlarge the picture to the window, without distortion (1 = enlarge, 0 = original size, centered) |

Without a resolution, the picture is 480 lines high and as wide as the shape of the display allows (640 to 1280 pixels),
for example 854x480 on a 16:9 display.

Example `config.txt`:

```
vga_resolution_width=1280
vga_resolution_height=1024
vga_fullscreen=1
```

### Trainer
For testing, these keys work in every mission, for your own side only. A message shows the new state, and a restart of the game switches all of it off.

| Key | Effect |
|---|---|
| F6 | Removes the fog from the whole map for the rest of the mission; it cannot be switched back on |
| F7 | Speed of the whole game: 1, 2, 4, 8 times, then 1 again |
| F8 | Instant production on or off: units, buildings and research are ready at once and cost next to nothing |
| F9 | Highest upgrades on or off: buildings go to their last level, beyond the limit of the map, and units to their last rank; they keep it when it is switched off |

# Build

Clone the repository and checkout the desired branch:

```sh
git clone https://github.com/kresimirv/OpenKKND.git
cd OpenKKND
git checkout master
```

For HD resolution support use `hd_resolution` branch instead:

```sh
git clone https://github.com/kresimirv/OpenKKND.git
cd OpenKKND
git checkout hd_resolution
```

## Windows (MSYS2 MINGW32)

1. Install [MSYS2](https://www.msys2.org/)
2. Open **MSYS2 MINGW32** (not MINGW64!) - run C:\msys64\mingw32.exe
3. Install dependencies:

```sh
pacman -Syu              # update (close terminal after, reopen MINGW32)
pacman -Su mingw-w64-i686-gcc mingw-w64-i686-SDL2 make cmake git
```

4. Clone & Build:

```sh
cd /home/
git clone https://github.com/kresimirv/OpenKKND.git
cd OpenKKND
git checkout hd_resolution
rm -rf build
cmake -B build -S . -G "Unix Makefiles" \
  -DCMAKE_BUILD_TYPE=Release \
  -DWIN32=TRUE \
  -DSDL2_INCLUDE_DIR=/mingw32/include \
  -DSDL2_LIBRARY=/mingw32/lib/libSDL2.dll.a \
  -DSDL2_MAIN=/mingw32/lib/libSDL2main.a
cmake --build build -j$(nproc)
```

### Package

Copy `/bin/OpenKKND.exe` and all `.dll` files from `C:\msys64\mingw32\bin` to your KKnD installation folder.

Create `config.txt` file in the game directory to set your desired resolution (see [Configuration](#configuration)).

## Linux

### Build SDL2 (32-bit)
```sh
curl -L https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz -o /tmp/SDL2-2.32.10.tar.gz
tar -xzf /tmp/SDL2-2.32.10.tar.gz -C /tmp
mkdir -p /tmp/SDL2-build && cd /tmp/SDL2-build
CFLAGS=-m32 CXXFLAGS=-m32 LDFLAGS=-m32 ../SDL2-2.32.10/configure --prefix=$HOME/.local/SDL2-install --libdir=$HOME/.local/SDL2-install/lib --host=i686-linux-gnu
make -j$(nproc)
make install
cd $HOME/.local/SDL2-install/lib && ln -sf libSDL2-2.0.so.0 libSDL2-2.0.so
```

### Clone & Build project
```sh
git clone https://github.com/kresimirv/OpenKKND.git
cd OpenKKND
git checkout hd_resolution
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DSDL2_CUSTOM_PREFIX=$HOME/.local/SDL2-install
cmake --build . -j$(nproc)
cd ../bin && ./OpenKKND
```

### Package

Copy `/bin/OpenKKND` to your KKnD installation folder.

Create `config.txt` file in the game directory to set your desired resolution (see [Configuration](#configuration)).

### AppImage

Build a portable self-contained AppImage (no dependencies needed at runtime):

**Debian/Ubuntu-based:**

```sh
sudo apt install build-essential cmake patchelf squashfs-tools
```

**Arch-based:**

```sh
sudo pacman -S base-devel cmake patchelf squashfs-tools
```

Then run:

```sh
git clone https://github.com/kresimirv/OpenKKND.git
cd OpenKKND
git checkout hd_resolution
./build-linux-appimage.sh
```

## 🚀 Purpose

The goal of this repository is to modernize the original game experience by:

* Enabling higher resolutions
* Fixing UI issues that appear at larger screen sizes
* Preserving original gameplay and compatibility
* Keeping engine modifications lightweight and maintainable
