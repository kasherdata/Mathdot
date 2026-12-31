/**************************************************************************/
/*  swap_chain_provider_d3d12.h                                           */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

#pragma once

// What RenderingDevice.screen_set_swap_chain_provider() takes a pointer to on Direct3D 12. A plugin that has to stand between
// the engine and the monitor (frame generation of a graphics card's maker, for example) fills it in. The engine contains no
// maker's code. Plugins can copy this file: it needs nothing else of the engine.
//
// All functions are called on the rendering thread. The struct has to stay in memory until the engine exits.

#include <d3d12.h>
#include <dxgi1_6.h>
#include <stdint.h>

#define MATHDOT_SWAP_CHAIN_PROVIDER_VERSION 1

struct MathdotSwapChainProviderD3D12 {
	uint32_t version; // MATHDOT_SWAP_CHAIN_PROVIDER_VERSION
	void *user; // Passed to every function.

	// Makes the swap chain of one window. S_OK with *r_swap_chain set (one reference, which the engine takes over): the engine
	// uses it. Anything else: the engine makes a plain one, so windows that the plugin doesn't care for can be declined.
	HRESULT (*create)(void *user, IDXGIFactory2 *factory, ID3D12CommandQueue *queue, HWND window, const DXGI_SWAP_CHAIN_DESC1 *desc, IDXGISwapChain3 **r_swap_chain);

	// Everything of this frame has been sent to the queue, Present() comes next. The queue is the one given to create(), and the
	// plugin may send work of its own to it. May be null.
	void (*before_present)(void *user, IDXGISwapChain3 *swap_chain);

	// The window has a new size, and the graphics card is idle. ResizeBuffers() comes next. May be null.
	void (*before_resize)(void *user, IDXGISwapChain3 *swap_chain);

	// The engine is about to let go of its last reference, and the graphics card is idle. May be null.
	void (*before_release)(void *user, IDXGISwapChain3 *swap_chain);
};
