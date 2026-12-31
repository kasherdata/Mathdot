// Frame generation bridge: a small plugin (GDExtension) that lets Mathdot show AMD's generated pictures between its own.
//
// How it works, in short:
//  1. Mathdot lets this plugin make the window's swap chain (swap_chain_provider_d3d12.h). The one it hands back is AMD's: it
//     makes the picture in between, and shows both evenly spaced, from two threads of its own.
//  2. Each frame the script side (frame_generation_effect.gd) hands over depth, movement, the camera, and the picture before
//     the interface is drawn on it. AMD compares that with the finished one and leaves the interface alone.
//  3. Just before the engine presents, this plugin sends AMD's preparation to the card. AMD's Present() does the rest.
// If a frame has no 3D picture (a menu, a loading screen), nothing is generated for it.
//
// Another maker's frame generation fits behind the same three functions (create, before_present, before_release).
// Build: see build.ps1 beside this file.
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <atomic>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <string>
#include <vector>
#include "gdextension_interface.h"
#include "swap_chain_provider_d3d12.h"
#include "api/include/ffx_api.h"
#include "api/include/ffx_api_types.h"
#include "api/include/ffx_api_loader.h"
#include "api/include/dx12/ffx_api_dx12.h"
#include "framegeneration/include/ffx_framegeneration.h"
#include "framegeneration/include/dx12/ffx_api_framegeneration_dx12.h"

namespace {

// ---------------------------------------------------------------------------------------
// AMD's side
// ---------------------------------------------------------------------------------------
struct Frame { // what the script hands over for the frame being drawn
	bool ready = false;
	ID3D12Resource *depth = nullptr, *motion = nullptr, *plain = nullptr;
	uint32_t rw = 0, rh = 0, dw = 0, dh = 0;
	bool reset = false;
	float jitter[2] = {}, frame_ms = 16.0f, near_plane = 0.05f, far_plane = 1000.0f, fov = 1.0f;
	float position[3] = {}, up[3] = {}, right[3] = {}, forward[3] = {};
};

struct Shot { // one picture on its way to a file (measuring only)
	ID3D12Resource *buffer = nullptr;
	D3D12_PLACED_SUBRESOURCE_FOOTPRINT place = {};
	uint64_t fence = 0;
	std::string file;
	uint32_t w = 0, h = 0;
};

std::recursive_mutex g_mutex; // AMD's contexts must never be used from two threads at once
HMODULE g_loader = nullptr, g_amd = nullptr;
ffxFunctions g_ffx = {};
ID3D12Device *g_device = nullptr;
HWND g_window = nullptr;
ID3D12CommandQueue *g_queue = nullptr;
IDXGISwapChain3 *g_chain = nullptr; // not our reference
ffxContext g_chain_ctx = nullptr, g_ctx = nullptr;
uint32_t g_w = 0, g_h = 0, g_rw = 0, g_rh = 0; // what g_ctx was made for
uint32_t g_chain_w = 0, g_chain_h = 0;
bool g_failed_ctx = false;
Frame g_frame;
bool g_wanted = true, g_active = false;
bool g_want_older = false;
uint32_t g_flags = 0;
uint64_t g_frame_id = 1;
uint64_t g_real = 0, g_generated = 0, g_errors = 0;
std::string g_version, g_chain_version, g_error;

const int RING = 6;
ID3D12CommandAllocator *g_alloc[RING] = {};
ID3D12GraphicsCommandList *g_list = nullptr;
ID3D12Fence *g_fence = nullptr;
uint64_t g_fence_value = 0, g_alloc_value[RING] = {};
HANDLE g_event = nullptr;
int g_turn = 0;

// Measuring: when each picture was really handed to Windows.
struct Tick { int64_t at; int32_t kind; };
std::vector<Tick> g_ticks;
std::mutex g_tick_mutex;
std::atomic<bool> g_log{ false };
std::string g_shot_folder;
int g_shots_left = 0, g_shot_number = 0;
std::vector<Shot> g_shots;

int64_t now() {
	LARGE_INTEGER t;
	QueryPerformanceCounter(&t);
	return t.QuadPart;
}
void tick(int kind) {
	if (g_log.load(std::memory_order_relaxed)) {
		std::lock_guard<std::mutex> lock(g_tick_mutex);
		g_ticks.push_back({ now(), kind });
	}
}

// Without frame generation, Present() returns before the card has drawn the picture: a thread notes when it really is done.
ID3D12CommandQueue *g_game_queue = nullptr;
ID3D12Fence *g_done_fence = nullptr;
std::atomic<uint64_t> g_done_wanted{ 0 };
HANDLE g_done_event = nullptr;
DWORD WINAPI watch_done(void *) {
	HANDLE done = CreateEventW(nullptr, FALSE, FALSE, nullptr);
	for (uint64_t next = 1;; next++) {
		while (g_done_wanted.load() < next) WaitForSingleObject(g_done_event, 1000);
		if (g_done_fence->GetCompletedValue() < next) {
			g_done_fence->SetEventOnCompletion(next, done);
			WaitForSingleObject(done, INFINITE);
		}
		tick(4);
	}
}
void note_done() {
	if (!g_game_queue || g_chain || !g_log.load(std::memory_order_relaxed)) return;
	if (!g_done_fence) {
		if (FAILED(g_device->CreateFence(0, D3D12_FENCE_FLAG_NONE, __uuidof(ID3D12Fence), (void **)&g_done_fence))) return;
		g_done_event = CreateEventW(nullptr, FALSE, FALSE, nullptr);
		CloseHandle(CreateThread(nullptr, 0, watch_done, nullptr, 0, nullptr));
	}
	g_game_queue->Signal(g_done_fence, g_done_wanted.load() + 1);
	g_done_wanted++;
	SetEvent(g_done_event);
}

typedef HRESULT(STDMETHODCALLTYPE *PfnPresent)(IDXGISwapChain *, UINT, UINT);
typedef HRESULT(STDMETHODCALLTYPE *PfnPresent1)(IDXGISwapChain1 *, UINT, UINT, const DXGI_PRESENT_PARAMETERS *);
PfnPresent g_present = nullptr;
PfnPresent1 g_present1 = nullptr;
thread_local bool t_in_present = false;
HRESULT STDMETHODCALLTYPE hook_present(IDXGISwapChain *c, UINT s, UINT f) {
	bool outer = !t_in_present;
	t_in_present = true;
	if (outer) tick(2);
	HRESULT r = g_present(c, s, f);
	if (outer) note_done();
	if (outer) t_in_present = false;
	return r;
}
HRESULT STDMETHODCALLTYPE hook_present1(IDXGISwapChain1 *c, UINT s, UINT f, const DXGI_PRESENT_PARAMETERS *p) {
	bool outer = !t_in_present;
	t_in_present = true;
	if (outer) tick(2);
	HRESULT r = g_present1(c, s, f, p);
	if (outer) note_done();
	if (outer) t_in_present = false;
	return r;
}

void fail(const std::string &text) {
	g_error = text;
	g_errors++;
}

void on_message(uint32_t, const wchar_t *message) {
	char text[512] = {};
	WideCharToMultiByte(CP_UTF8, 0, message, -1, text, sizeof(text) - 1, nullptr, nullptr);
	g_error = text;
}

void wait_for(uint64_t value) {
	if (g_fence && g_fence->GetCompletedValue() < value) {
		g_fence->SetEventOnCompletion(value, g_event);
		WaitForSingleObject(g_event, 5000);
	}
}

void save_shots(bool all) {
	for (size_t i = 0; i < g_shots.size();) {
		Shot &s = g_shots[i];
		if (!all && g_fence->GetCompletedValue() < s.fence) {
			i++;
			continue;
		}
		wait_for(s.fence);
		uint8_t *data = nullptr;
		if (SUCCEEDED(s.buffer->Map(0, nullptr, (void **)&data))) {
			FILE *f = nullptr;
			if (fopen_s(&f, s.file.c_str(), "wb") == 0 && f) {
				uint32_t head[2] = { s.w, s.h };
				fwrite(head, 4, 2, f);
				for (uint32_t y = 0; y < s.h; y++) {
					fwrite(data + size_t(y) * s.place.Footprint.RowPitch, 4, s.w, f);
				}
				fclose(f);
			}
			s.buffer->Unmap(0, nullptr);
		}
		s.buffer->Release();
		g_shots.erase(g_shots.begin() + i);
	}
}

void shoot(ID3D12GraphicsCommandList *list, const FfxApiResource &source, D3D12_RESOURCE_STATES state, const char *kind) {
	ID3D12Resource *texture = (ID3D12Resource *)source.resource;
	if (!texture) return;
	D3D12_RESOURCE_DESC d = texture->GetDesc();
	Shot s;
	UINT64 bytes = 0;
	g_device->GetCopyableFootprints(&d, 0, 1, 0, &s.place, nullptr, nullptr, &bytes);
	if (s.place.Footprint.RowPitch < d.Width * 4 || s.place.Footprint.RowPitch > d.Width * 4 + 255) return; // 4 bytes a pixel only
	D3D12_HEAP_PROPERTIES heap = {};
	heap.Type = D3D12_HEAP_TYPE_READBACK;
	D3D12_RESOURCE_DESC b = {};
	b.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
	b.Width = bytes;
	b.Height = b.DepthOrArraySize = b.MipLevels = 1;
	b.SampleDesc.Count = 1;
	b.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
	if (FAILED(g_device->CreateCommittedResource(&heap, D3D12_HEAP_FLAG_NONE, &b, D3D12_RESOURCE_STATE_COPY_DEST, nullptr, __uuidof(ID3D12Resource), (void **)&s.buffer))) return;
	D3D12_RESOURCE_BARRIER barrier = {};
	barrier.Transition.pResource = texture;
	barrier.Transition.StateBefore = state;
	barrier.Transition.StateAfter = D3D12_RESOURCE_STATE_COPY_SOURCE;
	bool move = (state & D3D12_RESOURCE_STATE_COPY_SOURCE) == 0;
	if (move) list->ResourceBarrier(1, &barrier);
	D3D12_TEXTURE_COPY_LOCATION to = {}, from = {};
	to.pResource = s.buffer;
	to.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;
	to.PlacedFootprint = s.place;
	from.pResource = texture;
	list->CopyTextureRegion(&to, 0, 0, 0, &from, nullptr);
	std::swap(barrier.Transition.StateBefore, barrier.Transition.StateAfter);
	if (move) list->ResourceBarrier(1, &barrier);
	s.w = (uint32_t)d.Width;
	s.h = d.Height;
	s.fence = g_fence_value + 3; // sent to the card with this frame, so certainly done with one three frames on
	char name[64];
	snprintf(name, sizeof(name), "/%04d_%s.raw", g_shot_number, kind);
	s.file = g_shot_folder + name;
	g_shots.push_back(s);
}

D3D12_RESOURCE_STATES d3d_state(uint32_t s) {
	uint32_t out = 0;
	if (s & FFX_API_RESOURCE_STATE_UNORDERED_ACCESS) out |= D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
	if (s & FFX_API_RESOURCE_STATE_COMPUTE_READ) out |= D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE;
	if (s & FFX_API_RESOURCE_STATE_PIXEL_READ) out |= D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE;
	if (s & FFX_API_RESOURCE_STATE_COPY_SRC) out |= D3D12_RESOURCE_STATE_COPY_SOURCE;
	return (D3D12_RESOURCE_STATES)out;
}

// Called by AMD's swap chain inside Present(), on the engine's rendering thread.
ffxReturnCode_t generate(ffxDispatchDescFrameGeneration *params, void *) {
	ffxReturnCode_t code = g_ffx.Dispatch(&g_ctx, &params->header);
	if (code != FFX_API_RETURN_OK) {
		fail("AMD could not generate a picture, code " + std::to_string(code));
		return code;
	}
	g_generated++;
	if (g_shots_left > 0) {
		ID3D12GraphicsCommandList *list = (ID3D12GraphicsCommandList *)params->commandList;
		shoot(list, params->outputs[0], d3d_state(params->outputs[0].state), "between");
		shoot(list, params->presentColor, d3d_state(params->presentColor.state), "real");
		g_shot_number++;
		g_shots_left--;
	}
	return code;
}

ffxReturnCode_t configure(bool on, const Frame *f) {
	ffxConfigureDescFrameGeneration c = {};
	c.header.type = FFX_API_CONFIGURE_DESC_TYPE_FRAMEGENERATION;
	c.swapChain = g_chain;
	c.frameGenerationEnabled = on;
	c.frameID = g_frame_id;
	if (on) {
		c.frameGenerationCallback = generate;
		c.HUDLessColor = ffxApiGetResourceDX12(f->plain, FFX_API_RESOURCE_STATE_COMPUTE_READ);
		c.generationRect = { 0, 0, (int32_t)f->dw, (int32_t)f->dh };
		c.flags = g_flags;
	}
	return g_ffx.Configure(&g_ctx, &c.header);
}

void stop_generating() { // waits until AMD has shown what it still holds
	if (g_active && g_ctx) {
		configure(false, nullptr);
	}
	g_active = false;
}

void drop_context() {
	stop_generating();
	if (g_ctx) {
		wait_for(g_fence_value);
		g_ffx.DestroyContext(&g_ctx, nullptr);
	}
	g_ctx = nullptr;
	g_failed_ctx = false;
	g_w = g_h = 0;
}

std::string version_of(ffxContext *ctx) {
	ffxQueryGetProviderVersion q = {};
	q.header.type = FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION;
	return g_ffx.Query(ctx, &q.header) == FFX_API_RETURN_OK && q.versionName ? q.versionName : "?";
}

bool make_lists() {
	if (g_list) return true;
	for (ID3D12CommandAllocator *&a : g_alloc) {
		if (!a && FAILED(g_device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, __uuidof(ID3D12CommandAllocator), (void **)&a))) return false;
	}
	if (!g_fence && FAILED(g_device->CreateFence(0, D3D12_FENCE_FLAG_NONE, __uuidof(ID3D12Fence), (void **)&g_fence))) return false;
	if (!g_event) g_event = CreateEventW(nullptr, FALSE, FALSE, nullptr);
	if (FAILED(g_device->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, g_alloc[0], nullptr, __uuidof(ID3D12GraphicsCommandList), (void **)&g_list))) return false;
	g_list->Close();
	return true;
}

std::string versions(uint64_t type, uint64_t *r_oldest);

// For trying what other cards get: AMD's older version (3.1) instead of the one it would choose here.
ffxOverrideVersion g_older = { { FFX_API_DESC_TYPE_OVERRIDE_VERSION, nullptr }, 0 };
ffxApiHeader *older(uint64_t type) {
	if (!g_want_older) return nullptr;
	versions(type, &g_older.versionId);
	return g_older.versionId ? &g_older.header : nullptr;
}

bool fits(uint32_t w, uint32_t h);

bool make_context(const Frame &f) {
	if ((g_ctx || g_failed_ctx) && g_w == g_chain_w && g_h == g_chain_h && f.rw <= g_rw && f.rh <= g_rh) {
		return g_ctx != nullptr;
	}
	drop_context();
	g_w = g_chain_w;
	g_h = g_chain_h;
	g_rw = f.rw > f.dw ? f.rw : f.dw;
	g_rh = f.rh > f.dh ? f.rh : f.dh;
	ffxCreateContextDescFrameGenerationVersion version = {};
	version.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION_VERSION;
	version.version = FFX_FRAMEGENERATION_VERSION;
	version.header.pNext = older(FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION);
	ffxCreateBackendDX12Desc backend = {};
	backend.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_BACKEND_DX12;
	backend.header.pNext = &version.header;
	backend.device = g_device;
	ffxCreateContextDescFrameGeneration create = {};
	create.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION;
	create.header.pNext = &backend.header;
	create.flags = FFX_FRAMEGENERATION_ENABLE_DEPTH_INVERTED;
	create.displaySize = { g_w, g_h };
	create.maxRenderSize = { g_rw, g_rh };
	create.backBufferFormat = FFX_API_SURFACE_FORMAT_R8G8B8A8_UNORM;
	ffxReturnCode_t code = g_ffx.CreateContext(&g_ctx, &create.header, nullptr);
	if (code != FFX_API_RETURN_OK) {
		g_ctx = nullptr;
		g_failed_ctx = true;
		fail("AMD's frame generation could not start, code " + std::to_string(code) + ". " + g_error);
		return false;
	}
	g_version = version_of(&g_ctx);
	return true;
}

// ---------------------------------------------------------------------------------------
// What Mathdot calls
// ---------------------------------------------------------------------------------------
HRESULT provider_create(void *, IDXGIFactory2 *factory, ID3D12CommandQueue *queue, HWND window, const DXGI_SWAP_CHAIN_DESC1 *desc, IDXGISwapChain3 **out) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	if (window != g_window || g_chain || desc->Format != DXGI_FORMAT_R8G8B8A8_UNORM) {
		return S_FALSE; // another window, or HDR output: the engine's own swap chain
	}
	DXGI_SWAP_CHAIN_DESC1 d = *desc;
	IDXGISwapChain4 *made = nullptr;
	ffxCreateContextDescFrameGenerationSwapChainVersionDX12 version = {};
	version.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATIONSWAPCHAIN_VERSION_DX12;
	version.version = FFX_FRAMEGENERATION_SWAPCHAIN_DX12_VERSION;
	version.header.pNext = older(FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATIONSWAPCHAIN_FOR_HWND_DX12);
	ffxCreateContextDescFrameGenerationSwapChainForHwndDX12 create = {};
	create.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATIONSWAPCHAIN_FOR_HWND_DX12;
	create.header.pNext = &version.header;
	create.swapchain = &made;
	create.hwnd = window;
	create.desc = &d;
	create.dxgiFactory = factory;
	create.gameQueue = queue;
	ffxReturnCode_t code = g_ffx.CreateContext(&g_chain_ctx, &create.header, nullptr);
	if (code != FFX_API_RETURN_OK || !made) {
		g_chain_ctx = nullptr;
		fail("AMD's swap chain could not be made, code " + std::to_string(code) + ". " + g_error);
		return E_FAIL;
	}
	g_chain_version = version_of(&g_chain_ctx);
	g_chain = made;
	g_chain_w = d.Width;
	g_chain_h = d.Height;
	g_queue = queue;
	*out = made;
	return S_OK;
}

void provider_before_present(void *, IDXGISwapChain3 *) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	tick(1);
	g_real++;
	Frame f = g_frame;
	g_frame.ready = false;
	g_frame_id++;
	if (!g_wanted || !f.ready || !fits(f.dw, f.dh) || !make_lists() || !make_context(f)) {
		stop_generating();
		g_frame_id++; // a gap in the numbers: AMD forgets the pictures before it
		return;
	}
	ffxReturnCode_t code = configure(true, &f);
	if (code != FFX_API_RETURN_OK) {
		fail("AMD's frame generation refused its settings, code " + std::to_string(code));
		stop_generating();
		return;
	}
	g_active = true;
	g_turn = (g_turn + 1) % RING;
	wait_for(g_alloc_value[g_turn]);
	g_alloc[g_turn]->Reset();
	g_list->Reset(g_alloc[g_turn], nullptr);
	ffxDispatchDescFrameGenerationPrepareV2 p = {};
	p.header.type = FFX_API_DISPATCH_DESC_TYPE_FRAMEGENERATION_PREPARE_V2;
	p.frameID = g_frame_id;
	p.flags = g_flags;
	p.commandList = g_list;
	p.renderSize = { f.rw, f.rh };
	p.jitterOffset = { f.jitter[0], f.jitter[1] };
	p.motionVectorScale = { (float)f.rw, (float)f.rh };
	p.frameTimeDelta = f.frame_ms;
	p.reset = f.reset;
	p.cameraNear = f.near_plane;
	p.cameraFar = f.far_plane;
	p.cameraFovAngleVertical = f.fov;
	p.viewSpaceToMetersFactor = 1.0f;
	// The script's last job of the frame reads all three, so the engine has already made them readable.
	p.depth = ffxApiGetResourceDX12(f.depth, FFX_API_RESOURCE_STATE_COMPUTE_READ);
	p.motionVectors = ffxApiGetResourceDX12(f.motion, FFX_API_RESOURCE_STATE_COMPUTE_READ);
	memcpy(p.cameraPosition, f.position, sizeof(f.position));
	memcpy(p.cameraUp, f.up, sizeof(f.up));
	memcpy(p.cameraRight, f.right, sizeof(f.right));
	memcpy(p.cameraForward, f.forward, sizeof(f.forward));
	code = g_ffx.Dispatch(&g_ctx, &p.header);
	g_list->Close();
	if (code != FFX_API_RETURN_OK) {
		fail("AMD's preparation failed, code " + std::to_string(code));
		stop_generating();
		return;
	}
	ID3D12CommandList *lists[] = { g_list };
	g_queue->ExecuteCommandLists(1, lists);
	g_queue->Signal(g_fence, ++g_fence_value);
	g_alloc_value[g_turn] = g_fence_value;
	save_shots(false);
}

void provider_before_resize(void *, IDXGISwapChain3 *) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	drop_context();
	g_frame.ready = false;
	g_chain_w = 0; // read again below, once the size is known
}

void provider_before_release(void *, IDXGISwapChain3 *) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	drop_context();
	g_frame.ready = false;
	if (g_chain_ctx) {
		g_ffx.DestroyContext(&g_chain_ctx, nullptr);
	}
	g_chain_ctx = nullptr;
	g_chain = nullptr;
	g_queue = nullptr;
}

MathdotSwapChainProviderD3D12 g_provider = { MATHDOT_SWAP_CHAIN_PROVIDER_VERSION, nullptr, provider_create, provider_before_present, provider_before_resize, provider_before_release };

// ---------------------------------------------------------------------------------------
// What the script calls
// ---------------------------------------------------------------------------------------
std::wstring widen(const std::string &s) {
	int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, nullptr, 0);
	std::wstring w(n, L'\0');
	MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, &w[0], n);
	w.resize(n > 0 ? n - 1 : 0);
	for (wchar_t &c : w) {
		if (c == L'/') c = L'\\';
	}
	return w;
}

std::string versions(uint64_t type, uint64_t *r_oldest) {
	uint64_t count = 0;
	ffxQueryDescGetVersions q = {};
	q.header.type = FFX_API_QUERY_DESC_TYPE_GET_VERSIONS;
	q.createDescType = type;
	q.device = g_device;
	q.outputCount = &count;
	if (g_ffx.Query(nullptr, &q.header) != FFX_API_RETURN_OK || count == 0) return "";
	std::vector<uint64_t> ids(count);
	std::vector<const char *> names(count);
	q.versionIds = ids.data();
	q.versionNames = names.data();
	if (g_ffx.Query(nullptr, &q.header) != FFX_API_RETURN_OK) return "";
	std::string text;
	if (r_oldest) *r_oldest = ids[count - 1];
	for (uint64_t i = 0; i < count; i++) text += (i ? "," : "") + std::string(names[i] ? names[i] : "?");
	return text;
}

std::string start(int64_t device, int64_t window, const std::string &folder) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	g_window = (HWND)window;
	if (g_device) return "";
	if (!device || !window) return "Direct3D 12 and a window are needed";
	std::wstring dir = widen(folder);
	// AMD's big file first, by its full path, so AMD's loader finds this copy.
	g_amd = LoadLibraryExW((dir + L"\\amd_fidelityfx_framegeneration_dx12.dll").c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	g_loader = LoadLibraryExW((dir + L"\\amd_fidelityfx_loader_dx12.dll").c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	if (!g_amd || !g_loader) return "AMD's files could not be loaded, Windows error " + std::to_string(GetLastError());
	ffxLoadFunctions(&g_ffx, g_loader);
	if (!g_ffx.CreateContext || !g_ffx.DestroyContext || !g_ffx.Configure || !g_ffx.Dispatch || !g_ffx.Query) return "AMD's loader is missing functions";
	g_device = (ID3D12Device *)device;
	if (versions(FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION, nullptr).empty()) {
		g_device = nullptr;
		return "this graphics card supports none of AMD's versions";
	}
	ffxConfigureDescGlobalDebug debug = {};
	debug.header.type = FFX_API_CONFIGURE_DESC_TYPE_GLOBALDEBUG;
	debug.effectId = FFX_API_EFFECT_ID_FRAMEGENERATION;
	debug.fpMessage = on_message;
	debug.debugLevel = FFX_API_CONFIGURE_GLOBALDEBUG_LEVEL_ERRORS;
	g_ffx.Configure(nullptr, &debug.header);
	return "";
}

void read_size() {
	DXGI_SWAP_CHAIN_DESC1 d = {};
	if (g_chain && g_chain_w == 0 && SUCCEEDED(g_chain->GetDesc1(&d))) {
		g_chain_w = d.Width;
		g_chain_h = d.Height;
	}
}

// The 3D picture fills the window from its upper left corner. Godot makes a full-screen window 2 pixels bigger than the monitor
// in one direction (so that Windows keeps other windows usable), those stay empty.
bool fits(uint32_t w, uint32_t h) {
	return w <= g_chain_w && h <= g_chain_h && g_chain_w - w <= 2 && g_chain_h - h <= 2;
}

// ints: depth, motion, picture before the interface, render w, render h, screen w, screen h, forget what came before
// floats: jitter x, y, frame ms, near, far, fov (radians), camera position, up, right, forward (3 each)
bool hand_over(const int64_t *in, const float *f) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	if (!g_chain || !in[0] || !in[1] || !in[2]) return false;
	read_size();
	Frame &t = g_frame;
	t.depth = (ID3D12Resource *)in[0];
	t.motion = (ID3D12Resource *)in[1];
	t.plain = (ID3D12Resource *)in[2];
	t.rw = (uint32_t)in[3];
	t.rh = (uint32_t)in[4];
	t.dw = (uint32_t)in[5];
	t.dh = (uint32_t)in[6];
	t.reset = in[7] != 0;
	t.jitter[0] = f[0];
	t.jitter[1] = f[1];
	t.frame_ms = f[2];
	t.near_plane = f[3];
	t.far_plane = f[4];
	t.fov = f[5];
	memcpy(t.position, f + 6, 12);
	memcpy(t.up, f + 9, 12);
	memcpy(t.right, f + 12, 12);
	memcpy(t.forward, f + 15, 12);
	t.ready = true;
	return true;
}

// "on=0|1" pauses or goes on without a new swap chain; "flags=N" AMD's debug drawing; "log=1|0" keeps the time of every
// picture; "shots=N:folder" saves the next N pairs of pictures.
std::string command(const std::string &text) {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	std::string key = text.substr(0, text.find('=')), value = text.find('=') == std::string::npos ? "" : text.substr(text.find('=') + 1);
	if (key == "on") {
		g_wanted = value == "1";
	} else if (key == "flags") {
		g_flags = (uint32_t)atoi(value.c_str());
	} else if (key == "begin") { // for measuring: the game starts its next frame, and has just read the controls
		tick(3);
	} else if (key == "queue") {
		g_game_queue = (ID3D12CommandQueue *)strtoull(value.c_str(), nullptr, 10);
	} else if (key == "window") { // how big the picture before the interface has to be
		read_size();
		return std::to_string(g_chain_w) + "," + std::to_string(g_chain_h);
	} else if (key == "older") { // before it is switched on
		g_want_older = value == "1";
	} else if (key == "shots") {
		g_shots_left = atoi(value.c_str());
		g_shot_number = 0;
		g_shot_folder = value.substr(value.find(':') + 1);
	} else if (key == "flush") {
		save_shots(true);
	} else if (key == "log" && value == "1") {
		if (!g_present && g_device) { // Windows' own swap chains share one function table: borrow it from a throwaway one
			IDXGIFactory2 *factory = nullptr;
			ID3D12CommandQueue *queue = nullptr;
			IDXGISwapChain1 *c = nullptr;
			D3D12_COMMAND_QUEUE_DESC q = {};
			DXGI_SWAP_CHAIN_DESC1 d = {};
			d.Width = d.Height = 64;
			d.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
			d.SampleDesc.Count = 1;
			d.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
			d.BufferCount = 2;
			d.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
			typedef HRESULT(WINAPI *PfnFactory)(UINT, REFIID, void **);
			PfnFactory make = (PfnFactory)GetProcAddress(GetModuleHandleW(L"dxgi.dll"), "CreateDXGIFactory2");
			if (make && SUCCEEDED(make(0, __uuidof(IDXGIFactory2), (void **)&factory)) && SUCCEEDED(g_device->CreateCommandQueue(&q, __uuidof(ID3D12CommandQueue), (void **)&queue)) && SUCCEEDED(factory->CreateSwapChainForComposition(queue, &d, nullptr, &c))) {
				void **table = *(void ***)c;
				DWORD old = 0;
				g_present = (PfnPresent)table[8];
				g_present1 = (PfnPresent1)table[22];
				if (VirtualProtect(&table[8], 15 * sizeof(void *), PAGE_READWRITE, &old)) {
					table[8] = (void *)hook_present;
					table[22] = (void *)hook_present1;
					VirtualProtect(&table[8], 15 * sizeof(void *), old, &old);
				}
			}
			if (c) c->Release();
			if (queue) queue->Release();
			if (factory) factory->Release();
		}
		std::lock_guard<std::mutex> ticks(g_tick_mutex);
		g_ticks.clear();
		g_ticks.reserve(200000);
		g_log = true;
	} else if (key == "log") { // the times, in microseconds: "f" the frame begins, "r" the engine hands its picture
		// over, "s" a picture goes to Windows, "d" the card has drawn it (without frame generation, where it goes to Windows before)
		g_log = false;
		std::lock_guard<std::mutex> ticks(g_tick_mutex);
		LARGE_INTEGER hz;
		QueryPerformanceFrequency(&hz);
		std::string out;
		for (const Tick &t : g_ticks) {
			out += (t.kind == 1 ? "r" : t.kind == 2 ? "s" : t.kind == 3 ? "f" : "d") + std::to_string((t.at - g_ticks[0].at) * 1000000 / hz.QuadPart) + " ";
		}
		return out;
	}
	return "";
}

std::string status() {
	std::lock_guard<std::recursive_mutex> lock(g_mutex);
	return "version=" + g_version + ";swap_chain=" + g_chain_version + ";possible=" + (g_device ? versions(FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION, nullptr) : "") +
			";ours=" + (g_chain ? "1" : "0") + ";active=" + (g_active ? "1" : "0") + ";real=" + std::to_string(g_real) + ";generated=" + std::to_string(g_generated) +
			";window=" + std::to_string(g_chain_w) + "x" + std::to_string(g_chain_h) + ";picture=" + std::to_string(g_frame.dw) + "x" + std::to_string(g_frame.dh) + ";failed=" + std::to_string(g_errors) + ";error=" + g_error;
}

// ---------------------------------------------------------------------------------------
// The engine's side: one class, "FrameGenerationBridge"
// ---------------------------------------------------------------------------------------
GDExtensionClassLibraryPtr g_library = nullptr;
GDExtensionInterfaceGetProcAddress g_get = nullptr;
GDExtensionInterfaceStringNewWithUtf8Chars g_string_new = nullptr;
GDExtensionInterfaceStringToUtf8Chars g_string_read = nullptr;
GDExtensionInterfaceStringNameNewWithUtf8Chars g_name_new = nullptr;
GDExtensionInterfacePackedInt64ArrayOperatorIndexConst g_int_at = nullptr;
GDExtensionInterfacePackedFloat32ArrayOperatorIndexConst g_float_at = nullptr;
GDExtensionInterfaceClassdbConstructObject2 g_construct = nullptr;
GDExtensionInterfaceObjectSetInstance g_set_instance = nullptr;
GDExtensionPtrDestructor g_string_free = nullptr, g_name_free = nullptr, g_ints_free = nullptr, g_floats_free = nullptr;
GDExtensionVariantFromTypeConstructorFunc g_from_string = nullptr, g_from_bool = nullptr, g_from_int = nullptr;
GDExtensionTypeFromVariantConstructorFunc g_to_string = nullptr, g_to_int = nullptr, g_to_ints = nullptr, g_to_floats = nullptr;

struct Name {
	uint8_t data[8] = {};
	explicit Name(const char *text) { g_name_new(data, text); }
	~Name() { g_name_free(data); }
};
struct Str {
	uint8_t data[8] = {};
	explicit Str(const char *text) { g_string_new(data, text); }
	~Str() { g_string_free(data); }
};

std::string read_string(GDExtensionConstStringPtr s) {
	GDExtensionInt n = g_string_read(s, nullptr, 0);
	std::string text((size_t)n, '\0');
	if (n > 0) {
		g_string_read(s, &text[0], n);
	}
	return text;
}

enum Method { START, PROVIDER, FRAME, COMMAND, STATUS };

// Godot calls a function either directly ("ptrcall") or with its values wrapped ("call").
void do_ptrcall(void *userdata, GDExtensionClassInstancePtr, const GDExtensionConstTypePtr *args, GDExtensionTypePtr ret) {
	std::string text;
	switch ((Method)(intptr_t)userdata) {
		case START:
			text = start(*(const int64_t *)args[0], *(const int64_t *)args[1], read_string(args[2]));
			break;
		case COMMAND:
			text = command(read_string(args[0]));
			break;
		case STATUS:
			text = status();
			break;
		case FRAME:
			*(GDExtensionBool *)ret = hand_over(g_int_at(args[0], 0), g_float_at(args[1], 0));
			return;
		case PROVIDER:
			*(int64_t *)ret = (int64_t)(intptr_t)&g_provider;
			return;
	}
	// The return place already holds an empty String.
	g_string_free(ret);
	g_string_new(ret, text.c_str());
}

void do_call(void *userdata, GDExtensionClassInstancePtr self, const GDExtensionConstVariantPtr *args, GDExtensionInt count, GDExtensionVariantPtr ret, GDExtensionCallError *error) {
	static const int needed[] = { 3, 0, 2, 1, 0 };
	Method m = (Method)(intptr_t)userdata;
	error->error = GDEXTENSION_CALL_OK;
	if (count != needed[m]) {
		error->error = count < needed[m] ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS : GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS;
		error->expected = needed[m];
		return;
	}
	if (m == FRAME) {
		uint8_t ints[16], floats[16];
		g_to_ints(ints, (GDExtensionVariantPtr)args[0]);
		g_to_floats(floats, (GDExtensionVariantPtr)args[1]);
		const void *raw[] = { ints, floats };
		GDExtensionBool ok = 0;
		do_ptrcall(userdata, self, raw, &ok);
		g_ints_free(ints);
		g_floats_free(floats);
		g_from_bool(ret, &ok);
		return;
	}
	if (m == PROVIDER) {
		int64_t address = 0;
		do_ptrcall(userdata, self, nullptr, &address);
		g_from_int(ret, &address);
		return;
	}
	Str out("");
	if (m == START) {
		int64_t device = 0, window = 0;
		uint8_t folder[8];
		g_to_int(&device, (GDExtensionVariantPtr)args[0]);
		g_to_int(&window, (GDExtensionVariantPtr)args[1]);
		g_to_string(folder, (GDExtensionVariantPtr)args[2]);
		const void *raw[] = { &device, &window, folder };
		do_ptrcall(userdata, self, raw, out.data);
		g_string_free(folder);
	} else if (m == COMMAND) {
		uint8_t line[8];
		g_to_string(line, (GDExtensionVariantPtr)args[0]);
		const void *raw[] = { line };
		do_ptrcall(userdata, self, raw, out.data);
		g_string_free(line);
	} else {
		do_ptrcall(userdata, self, nullptr, out.data);
	}
	g_from_string(ret, out.data);
}

GDExtensionObjectPtr create_instance(void *, GDExtensionBool) {
	Name parent("RefCounted"), self("FrameGenerationBridge");
	GDExtensionObjectPtr object = g_construct(parent.data);
	g_set_instance(object, self.data, object);
	return object;
}
void free_instance(void *, GDExtensionClassInstancePtr) {}

void add_method(const char *name, Method m, std::vector<GDExtensionVariantType> types, GDExtensionVariantType returns) {
	Name class_name("FrameGenerationBridge"), method_name(name), blank("");
	Str hint("");
	auto info = [&](GDExtensionVariantType t) {
		GDExtensionPropertyInfo p = {};
		p.type = t;
		p.name = blank.data;
		p.class_name = blank.data;
		p.hint_string = hint.data;
		p.usage = 6;
		return p;
	};
	std::vector<GDExtensionPropertyInfo> args;
	std::vector<GDExtensionClassMethodArgumentMetadata> meta;
	for (GDExtensionVariantType t : types) {
		args.push_back(info(t));
		meta.push_back(GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE);
	}
	GDExtensionPropertyInfo ret = info(returns);
	GDExtensionClassMethodInfo method = {};
	method.name = method_name.data;
	method.method_userdata = (void *)(intptr_t)m;
	method.call_func = do_call;
	method.ptrcall_func = do_ptrcall;
	method.method_flags = GDEXTENSION_METHOD_FLAGS_DEFAULT;
	method.has_return_value = returns != GDEXTENSION_VARIANT_TYPE_NIL;
	method.return_value_info = &ret;
	method.argument_count = (uint32_t)args.size();
	method.arguments_info = args.data();
	method.arguments_metadata = meta.data();
	((GDExtensionInterfaceClassdbRegisterExtensionClassMethod)g_get("classdb_register_extension_class_method"))(g_library, class_name.data, &method);
}

void initialize(void *, GDExtensionInitializationLevel level) {
	if (level != GDEXTENSION_INITIALIZATION_SCENE) {
		return;
	}
	Name class_name("FrameGenerationBridge"), parent("RefCounted");
	GDExtensionClassCreationInfo5 info = {};
	info.is_exposed = 1;
	info.create_instance_func = create_instance;
	info.free_instance_func = free_instance;
	((GDExtensionInterfaceClassdbRegisterExtensionClass5)g_get("classdb_register_extension_class5"))(g_library, class_name.data, parent.data, &info);
	add_method("start", START, { GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING }, GDEXTENSION_VARIANT_TYPE_STRING);
	add_method("provider", PROVIDER, {}, GDEXTENSION_VARIANT_TYPE_INT);
	add_method("frame", FRAME, { GDEXTENSION_VARIANT_TYPE_PACKED_INT64_ARRAY, GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY }, GDEXTENSION_VARIANT_TYPE_BOOL);
	add_method("command", COMMAND, { GDEXTENSION_VARIANT_TYPE_STRING }, GDEXTENSION_VARIANT_TYPE_STRING);
	add_method("status", STATUS, {}, GDEXTENSION_VARIANT_TYPE_STRING);
}

void deinitialize(void *, GDExtensionInitializationLevel level) {
	if (level != GDEXTENSION_INITIALIZATION_SCENE) {
		return;
	}
	Name class_name("FrameGenerationBridge");
	((GDExtensionInterfaceClassdbUnregisterExtensionClass)g_get("classdb_unregister_extension_class"))(g_library, class_name.data);
	// AMD's own memory and the swap chain stay until the program ends, just after this: Godot is
	// still closing its card work here, and freeing under it would crash.
	HMODULE self = nullptr;
	GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCWSTR)&deinitialize, &self);
}

} // namespace

extern "C" __declspec(dllexport) GDExtensionBool frame_generation_init(GDExtensionInterfaceGetProcAddress get, GDExtensionClassLibraryPtr library, GDExtensionInitialization *init) {
	g_get = get;
	g_library = library;
	g_string_new = (GDExtensionInterfaceStringNewWithUtf8Chars)get("string_new_with_utf8_chars");
	g_string_read = (GDExtensionInterfaceStringToUtf8Chars)get("string_to_utf8_chars");
	g_name_new = (GDExtensionInterfaceStringNameNewWithUtf8Chars)get("string_name_new_with_utf8_chars");
	g_int_at = (GDExtensionInterfacePackedInt64ArrayOperatorIndexConst)get("packed_int64_array_operator_index_const");
	g_float_at = (GDExtensionInterfacePackedFloat32ArrayOperatorIndexConst)get("packed_float32_array_operator_index_const");
	g_construct = (GDExtensionInterfaceClassdbConstructObject2)get("classdb_construct_object2");
	g_set_instance = (GDExtensionInterfaceObjectSetInstance)get("object_set_instance");
	auto destructor = (GDExtensionInterfaceVariantGetPtrDestructor)get("variant_get_ptr_destructor");
	g_string_free = destructor(GDEXTENSION_VARIANT_TYPE_STRING);
	g_name_free = destructor(GDEXTENSION_VARIANT_TYPE_STRING_NAME);
	g_ints_free = destructor(GDEXTENSION_VARIANT_TYPE_PACKED_INT64_ARRAY);
	g_floats_free = destructor(GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY);
	auto from = (GDExtensionInterfaceGetVariantFromTypeConstructor)get("get_variant_from_type_constructor");
	g_from_string = from(GDEXTENSION_VARIANT_TYPE_STRING);
	g_from_bool = from(GDEXTENSION_VARIANT_TYPE_BOOL);
	g_from_int = from(GDEXTENSION_VARIANT_TYPE_INT);
	auto to = (GDExtensionInterfaceGetVariantToTypeConstructor)get("get_variant_to_type_constructor");
	g_to_string = to(GDEXTENSION_VARIANT_TYPE_STRING);
	g_to_int = to(GDEXTENSION_VARIANT_TYPE_INT);
	g_to_ints = to(GDEXTENSION_VARIANT_TYPE_PACKED_INT64_ARRAY);
	g_to_floats = to(GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY);
	init->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
	init->initialize = initialize;
	init->deinitialize = deinitialize;
	return 1;
}
