#pragma once
// Force-included for the wasm32 build: libstdc++ pulls these in transitively, libc++ does not.
#ifdef __cplusplus
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#endif
