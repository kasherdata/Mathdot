// FSR 4 bridge: a small Godot plugin (GDExtension) that lets a game use AMD's FSR 4
// picture upscaler, which Godot 4.8 does not have built in.
//
// How it works, in short:
//  1. The script side (upscaler_effect.gd) finishes the 3D picture and starts a small "marker"
//     job on the graphics card, with an unusual size so we can recognise it.
//  2. This plugin watches the list of jobs Godot sends to the card (Direct3D 12). When the
//     marker comes by, it puts AMD's FSR 4 work there instead.
//  3. FSR 4 changes some settings of that list, so the plugin puts Godot's own back.
// If FSR 4 is not ready the marker job itself runs: a plain, soft enlargement. So the
// player always gets a picture.
//
// Build: see build.ps1 beside this file.
#include <windows.h>
#include <d3d12.h>
#include <atomic>
#include <mutex>
#include <string>
#include <vector>
#include <cstdio>
#include <cstring>
#include "gdextension_interface.h"
#include "api/include/ffx_api.h"
#include "api/include/ffx_api_types.h"
#include "api/include/ffx_api_loader.h"
#include "api/include/dx12/ffx_api_dx12.h"
#include "upscalers/include/ffx_upscale.h"

// ---------------------------------------------------------------------------------------
// The FSR side
// ---------------------------------------------------------------------------------------
namespace {

struct Job {
	UINT gx = 0, gy = 0, gz = 0; // the marker's group counts
	void *context_key = nullptr;
	ffxDispatchDescUpscale desc = {};
	int age = 0;
};

struct Context {
	int64_t key = 0; // one per screen that uses FSR 4
	ffxContext ctx = nullptr;
	uint32_t rw = 0, rh = 0, uw = 0, uh = 0;
	bool failed = false;
};

struct Retired {
	ffxContext ctx = nullptr;
	int frames_left = 0;
};

std::mutex g_mutex;
HMODULE g_loader = nullptr;
HMODULE g_upscaler = nullptr;
ffxFunctions g_ffx = {};
ID3D12Device *g_device = nullptr;
std::vector<Context> g_contexts;
std::vector<Retired> g_retired;
std::vector<Job> g_jobs;
std::atomic<int> g_armed{ 0 };
std::string g_version;
std::string g_error;
uint64_t g_done = 0; // FSR dispatches recorded
uint64_t g_failed = 0; // FSR dispatches that returned an error

void set_error(const std::string &text) { g_error = text; }

void on_ffx_message(uint32_t type, const wchar_t *message) {
	char text[512] = {};
	WideCharToMultiByte(CP_UTF8, 0, message, -1, text, sizeof(text) - 1, nullptr, nullptr);
	g_error = std::string(type == FFX_API_MESSAGE_TYPE_ERROR ? "FSR error: " : "FSR warning: ") + text;
}

// --- Remembering Godot's own settings on each list, to put them back afterwards ---------
struct ListState {
	void *list = nullptr;
	ID3D12DescriptorHeap *heaps[2] = {};
	UINT heap_count = 0;
	ID3D12RootSignature *compute_root = nullptr;
	ID3D12PipelineState *pso = nullptr;
};
thread_local ListState t_states[8];
thread_local int t_next = 0;
thread_local bool t_inside = false; // true while FSR itself is writing to the list

ListState &state_of(void *list) {
	for (ListState &s : t_states) {
		if (s.list == list) {
			return s;
		}
	}
	ListState &s = t_states[t_next];
	t_next = (t_next + 1) % 8;
	s = ListState();
	s.list = list;
	return s;
}

typedef HRESULT(STDMETHODCALLTYPE *PfnReset)(ID3D12GraphicsCommandList *, ID3D12CommandAllocator *, ID3D12PipelineState *);
typedef void(STDMETHODCALLTYPE *PfnDispatch)(ID3D12GraphicsCommandList *, UINT, UINT, UINT);
typedef void(STDMETHODCALLTYPE *PfnSetPSO)(ID3D12GraphicsCommandList *, ID3D12PipelineState *);
typedef void(STDMETHODCALLTYPE *PfnSetHeaps)(ID3D12GraphicsCommandList *, UINT, ID3D12DescriptorHeap *const *);
typedef void(STDMETHODCALLTYPE *PfnSetRoot)(ID3D12GraphicsCommandList *, ID3D12RootSignature *);

// Places in the ID3D12GraphicsCommandList function table (fixed by Windows, see d3d12.h).
enum { SLOT_RESET = 10, SLOT_DISPATCH = 14, SLOT_PSO = 25, SLOT_HEAPS = 28, SLOT_COMPUTE_ROOT = 29 };

struct Table {
	void **vtable = nullptr;
	PfnReset reset = nullptr;
	PfnDispatch dispatch = nullptr;
	PfnSetPSO pso = nullptr;
	PfnSetHeaps heaps = nullptr;
	PfnSetRoot root = nullptr;
};
Table g_tables[4];
std::atomic<int> g_table_count{ 0 };

const Table &table_of(void *list) {
	void **vtable = *reinterpret_cast<void ***>(list);
	int n = g_table_count.load(std::memory_order_acquire);
	for (int i = 0; i < n; i++) {
		if (g_tables[i].vtable == vtable) {
			return g_tables[i];
		}
	}
	return g_tables[0];
}

enum Outcome { NOT_OURS, WORKED, FAILED };

Outcome run_fsr(ID3D12GraphicsCommandList *list, UINT x, UINT y, UINT z) {
	std::lock_guard<std::mutex> lock(g_mutex);
	for (size_t i = 0; i < g_jobs.size(); i++) {
		Job job = g_jobs[i];
		if (job.gx != x || job.gy != y || job.gz != z) {
			continue;
		}
		g_jobs.erase(g_jobs.begin() + i);
		g_armed.store((int)g_jobs.size(), std::memory_order_release);
		job.desc.commandList = list;
		ffxReturnCode_t code = g_ffx.Dispatch(&job.context_key, &job.desc.header);
		if (code != FFX_API_RETURN_OK) {
			set_error("FSR dispatch failed, code " + std::to_string(code) + ". " + g_error);
			g_failed++;
			return FAILED;
		}
		g_done++;
		return WORKED;
	}
	return NOT_OURS;
}

HRESULT STDMETHODCALLTYPE hook_reset(ID3D12GraphicsCommandList *list, ID3D12CommandAllocator *alloc, ID3D12PipelineState *pso) {
	ListState &s = state_of(list);
	s = ListState();
	s.list = list;
	s.pso = pso;
	return table_of(list).reset(list, alloc, pso);
}

void STDMETHODCALLTYPE hook_pso(ID3D12GraphicsCommandList *list, ID3D12PipelineState *pso) {
	if (!t_inside) {
		state_of(list).pso = pso;
	}
	table_of(list).pso(list, pso);
}

void STDMETHODCALLTYPE hook_heaps(ID3D12GraphicsCommandList *list, UINT count, ID3D12DescriptorHeap *const *heaps) {
	if (!t_inside) {
		ListState &s = state_of(list);
		s.heap_count = count > 2 ? 2 : count;
		for (UINT i = 0; i < s.heap_count; i++) {
			s.heaps[i] = heaps[i];
		}
	}
	table_of(list).heaps(list, count, heaps);
}

void STDMETHODCALLTYPE hook_root(ID3D12GraphicsCommandList *list, ID3D12RootSignature *root) {
	if (!t_inside) {
		state_of(list).compute_root = root;
	}
	table_of(list).root(list, root);
}

constexpr UINT MARKER_Z = 13;

void STDMETHODCALLTYPE hook_dispatch(ID3D12GraphicsCommandList *list, UINT x, UINT y, UINT z) {
	const Table &table = table_of(list);
	if (t_inside || z != MARKER_Z || g_armed.load(std::memory_order_acquire) == 0) {
		table.dispatch(list, x, y, z);
		return;
	}
	ListState before = state_of(list);
	t_inside = true;
	Outcome outcome = run_fsr(list, x, y, z);
	t_inside = false;
	if (outcome == NOT_OURS) {
		table.dispatch(list, x, y, z);
		return;
	}
	// Put Godot's settings back, whether it worked or not. When it failed, the marker's own
	// picture bindings are gone too, so the marker cannot run instead: the script sees the
	// "failed" count go up and switches FSR 4 off.
	if (before.heap_count > 0) {
		table.heaps(list, before.heap_count, before.heaps);
	}
	if (before.compute_root) {
		table.root(list, before.compute_root);
	}
	if (before.pso) {
		table.pso(list, before.pso);
	}
}

bool patch(void **vtable, int slot, void *replacement, void **original) {
	DWORD old = 0;
	if (!VirtualProtect(&vtable[slot], sizeof(void *), PAGE_READWRITE, &old)) {
		return false;
	}
	*original = vtable[slot];
	vtable[slot] = replacement;
	VirtualProtect(&vtable[slot], sizeof(void *), old, &old);
	return true;
}

bool hook_list(ID3D12GraphicsCommandList *list) {
	void **vtable = *reinterpret_cast<void ***>(list);
	int n = g_table_count.load();
	for (int i = 0; i < n; i++) {
		if (g_tables[i].vtable == vtable) {
			return true;
		}
	}
	if (n >= 4) {
		return false;
	}
	// Fill the entry first: other threads may call through the hooks at once.
	Table &t = g_tables[n];
	t.vtable = vtable;
	t.reset = (PfnReset)vtable[SLOT_RESET];
	t.dispatch = (PfnDispatch)vtable[SLOT_DISPATCH];
	t.pso = (PfnSetPSO)vtable[SLOT_PSO];
	t.heaps = (PfnSetHeaps)vtable[SLOT_HEAPS];
	t.root = (PfnSetRoot)vtable[SLOT_COMPUTE_ROOT];
	g_table_count.store(n + 1, std::memory_order_release);
	void *unused = nullptr;
	bool ok = patch(vtable, SLOT_RESET, (void *)hook_reset, &unused);
	ok = ok && patch(vtable, SLOT_PSO, (void *)hook_pso, &unused);
	ok = ok && patch(vtable, SLOT_HEAPS, (void *)hook_heaps, &unused);
	ok = ok && patch(vtable, SLOT_COMPUTE_ROOT, (void *)hook_root, &unused);
	ok = ok && patch(vtable, SLOT_DISPATCH, (void *)hook_dispatch, &unused);
	return ok;
}

bool install_hooks() {
	const D3D12_COMMAND_LIST_TYPE types[] = { D3D12_COMMAND_LIST_TYPE_DIRECT, D3D12_COMMAND_LIST_TYPE_COMPUTE };
	for (D3D12_COMMAND_LIST_TYPE type : types) {
		ID3D12CommandAllocator *alloc = nullptr;
		ID3D12GraphicsCommandList *list = nullptr;
		bool ok = SUCCEEDED(g_device->CreateCommandAllocator(type, __uuidof(ID3D12CommandAllocator), (void **)&alloc)) &&
				SUCCEEDED(g_device->CreateCommandList(0, type, alloc, nullptr, __uuidof(ID3D12GraphicsCommandList), (void **)&list));
		if (ok) {
			ok = hook_list(list); // while recording
			list->Close();
			ok = ok && hook_list(list); // after closing, in case Windows swaps the table
		}
		if (list) {
			list->Release();
		}
		if (alloc) {
			alloc->Release();
		}
		if (!ok) {
			return false;
		}
	}
	return true;
}

void retire(Context &c) {
	if (c.ctx) {
		g_retired.push_back({ c.ctx, 12 });
	}
	c.ctx = nullptr;
}

void sweep_retired() {
	for (size_t i = 0; i < g_retired.size();) {
		if (--g_retired[i].frames_left <= 0) {
			g_ffx.DestroyContext(&g_retired[i].ctx, nullptr);
			g_retired.erase(g_retired.begin() + i);
		} else {
			i++;
		}
	}
}

std::string fsr_start(int64_t device, const std::string &folder) {
	std::lock_guard<std::mutex> lock(g_mutex);
	if (g_device) {
		return "";
	}
	if (!device) {
		return "Godot is not running on Direct3D 12";
	}
	auto widen = [](const std::string &s) {
		int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, nullptr, 0);
		std::wstring w(n, L'\0');
		MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, &w[0], n);
		w.resize(n > 0 ? n - 1 : 0);
		for (wchar_t &c : w) {
			if (c == L'/') {
				c = L'\\';
			}
		}
		return w;
	};
	std::wstring dir = widen(folder);
	// The upscaler is loaded first by its full path, so AMD's loader finds this copy.
	g_upscaler = LoadLibraryExW((dir + L"\\amd_fidelityfx_upscaler_dx12.dll").c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	g_loader = LoadLibraryExW((dir + L"\\amd_fidelityfx_loader_dx12.dll").c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	if (!g_upscaler || !g_loader) {
		return "AMD's FSR files could not be loaded, Windows error " + std::to_string(GetLastError());
	}
	ffxLoadFunctions(&g_ffx, g_loader);
	if (!g_ffx.CreateContext || !g_ffx.DestroyContext || !g_ffx.Dispatch || !g_ffx.Query) {
		return "AMD's FSR loader is missing functions";
	}
	g_device = reinterpret_cast<ID3D12Device *>(device);
	if (!install_hooks()) {
		g_device = nullptr;
		return "could not watch Direct3D's command lists";
	}
	return "";
}

// The versions this card can run, newest first, as "4.1.2,3.1.5".
std::string fsr_versions() {
	std::lock_guard<std::mutex> lock(g_mutex);
	if (!g_device) {
		return "";
	}
	uint64_t count = 0;
	ffxQueryDescGetVersions query = {};
	query.header.type = FFX_API_QUERY_DESC_TYPE_GET_VERSIONS;
	query.createDescType = FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE;
	query.device = g_device;
	query.outputCount = &count;
	if (g_ffx.Query(nullptr, &query.header) != FFX_API_RETURN_OK || count == 0) {
		return "";
	}
	std::vector<uint64_t> ids(count);
	std::vector<const char *> names(count);
	query.versionIds = ids.data();
	query.versionNames = names.data();
	if (g_ffx.Query(nullptr, &query.header) != FFX_API_RETURN_OK) {
		return "";
	}
	std::string text;
	for (uint64_t i = 0; i < count; i++) {
		text += (i ? "," : "") + std::string(names[i] ? names[i] : "?");
	}
	return text;
}

Context *context_for(int64_t key, uint32_t rw, uint32_t rh, uint32_t uw, uint32_t uh) {
	Context *found = nullptr;
	for (Context &c : g_contexts) {
		if (c.key == key) {
			found = &c;
		}
	}
	if (!found) {
		g_contexts.push_back({});
		found = &g_contexts.back();
		found->key = key;
	}
	if ((found->ctx || found->failed) && found->rw == rw && found->rh == rh && found->uw == uw && found->uh == uh) {
		return found->ctx ? found : nullptr;
	}
	retire(*found);
	found->rw = rw;
	found->rh = rh;
	found->uw = uw;
	found->uh = uh;

	ffxCreateContextDescUpscaleVersion version = {};
	version.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE_VERSION;
	version.version = FFX_UPSCALER_VERSION;
	ffxCreateBackendDX12Desc backend = {};
	backend.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_BACKEND_DX12;
	backend.header.pNext = &version.header;
	backend.device = g_device;
	ffxCreateContextDescUpscale create = {};
	create.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE;
	create.header.pNext = &backend.header;
	create.flags = FFX_UPSCALE_ENABLE_HIGH_DYNAMIC_RANGE | FFX_UPSCALE_ENABLE_DEPTH_INVERTED | FFX_UPSCALE_ENABLE_AUTO_EXPOSURE;
	create.maxRenderSize = { rw, rh };
	create.maxUpscaleSize = { uw, uh };
	create.fpMessage = on_ffx_message;
	ffxReturnCode_t code = g_ffx.CreateContext(&found->ctx, &create.header, nullptr);
	found->failed = code != FFX_API_RETURN_OK;
	if (found->failed) {
		found->ctx = nullptr;
		set_error("FSR could not start, code " + std::to_string(code) + ". " + g_error);
		return nullptr;
	}
	ffxQueryGetProviderVersion provider = {};
	provider.header.type = FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION;
	if (g_ffx.Query(&found->ctx, &provider.header) == FFX_API_RETURN_OK && provider.versionName) {
		g_version = provider.versionName;
	}
	return found;
}

// ints: key, colour, depth, motion, output, render w, render h, screen w, screen h, reset,
//       marker groups x, marker groups y
// floats: jitter x, jitter y, motion scale x, motion scale y, sharpness, frame ms, near, far, fov (radians)
bool fsr_arm(const int64_t *in, const float *f) {
	std::lock_guard<std::mutex> lock(g_mutex);
	if (!g_device) {
		return false;
	}
	sweep_retired();
	for (size_t i = 0; i < g_jobs.size();) { // a job whose marker never came by
		if (++g_jobs[i].age > 8) {
			g_jobs.erase(g_jobs.begin() + i);
		} else {
			i++;
		}
	}
	Context *c = context_for(in[0], (uint32_t)in[5], (uint32_t)in[6], (uint32_t)in[7], (uint32_t)in[8]);
	if (!c || !in[1] || !in[2] || !in[3] || !in[4]) {
		return false;
	}
	Job job;
	job.gx = (UINT)in[10];
	job.gy = (UINT)in[11];
	job.gz = MARKER_Z;
	job.context_key = c->ctx;
	ffxDispatchDescUpscale &d = job.desc;
	d.header.type = FFX_API_DISPATCH_DESC_TYPE_UPSCALE;
	// Godot has already put these in the right state for the marker, so AMD's code need not.
	d.color = ffxApiGetResourceDX12((ID3D12Resource *)in[1], FFX_API_RESOURCE_STATE_COMPUTE_READ);
	d.depth = ffxApiGetResourceDX12((ID3D12Resource *)in[2], FFX_API_RESOURCE_STATE_COMPUTE_READ);
	d.motionVectors = ffxApiGetResourceDX12((ID3D12Resource *)in[3], FFX_API_RESOURCE_STATE_COMPUTE_READ);
	d.output = ffxApiGetResourceDX12((ID3D12Resource *)in[4], FFX_API_RESOURCE_STATE_UNORDERED_ACCESS);
	d.jitterOffset = { f[0], f[1] };
	d.motionVectorScale = { f[2], f[3] };
	d.renderSize = { (uint32_t)in[5], (uint32_t)in[6] };
	d.upscaleSize = { (uint32_t)in[7], (uint32_t)in[8] };
	d.enableSharpening = f[4] > 0.0f;
	d.sharpness = f[4];
	d.frameTimeDelta = f[5];
	d.preExposure = 1.0f;
	d.reset = in[9] != 0;
	// AMD's rule for a reversed depth buffer: near and far are swapped.
	d.cameraNear = f[7];
	d.cameraFar = f[6];
	d.cameraFovAngleVertical = f[8];
	d.viewSpaceToMetersFactor = 1.0f;
	g_jobs.push_back(job);
	g_armed.store((int)g_jobs.size(), std::memory_order_release);
	return true;
}

// Gives the memory of one screen back once the card is done with it. Key 0: only counts one more picture
// for what waits (needed after FSR is switched off, when fsr_arm no longer does it).
void fsr_forget(int64_t key) {
	std::lock_guard<std::mutex> lock(g_mutex);
	if (key == 0) {
		sweep_retired();
		return;
	}
	for (size_t i = 0; i < g_contexts.size(); i++) {
		if (g_contexts[i].key == key) {
			retire(g_contexts[i]);
			g_contexts.erase(g_contexts.begin() + i);
			return;
		}
	}
}

std::string fsr_status() {
	std::lock_guard<std::mutex> lock(g_mutex);
	return "version=" + g_version + ";done=" + std::to_string(g_done) + ";failed=" + std::to_string(g_failed) +
			";waiting=" + std::to_string(g_jobs.size()) + ";tables=" + std::to_string(g_table_count.load()) + ";error=" + g_error;
}

// ---------------------------------------------------------------------------------------
// The Godot side: one class, "MathdotUpscalerBridge", with five functions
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
GDExtensionVariantFromTypeConstructorFunc g_from_string = nullptr, g_from_bool = nullptr;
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

enum Method { START, VERSIONS, ARM, FORGET, STATUS };

// Godot calls a function either directly ("ptrcall") or with its values wrapped ("call").
void do_ptrcall(void *userdata, GDExtensionClassInstancePtr, const GDExtensionConstTypePtr *args, GDExtensionTypePtr ret) {
	std::string text;
	switch ((Method)(intptr_t)userdata) {
		case START:
			text = fsr_start(*(const int64_t *)args[0], read_string(args[1]));
			break;
		case VERSIONS:
			text = fsr_versions();
			break;
		case STATUS:
			text = fsr_status();
			break;
		case ARM:
			*(GDExtensionBool *)ret = fsr_arm(g_int_at(args[0], 0), g_float_at(args[1], 0));
			return;
		case FORGET:
			fsr_forget(*(const int64_t *)args[0]);
			return;
	}
	// The return place already holds an empty String.
	g_string_free(ret);
	g_string_new(ret, text.c_str());
}

void do_call(void *userdata, GDExtensionClassInstancePtr self, const GDExtensionConstVariantPtr *args, GDExtensionInt count, GDExtensionVariantPtr ret, GDExtensionCallError *error) {
	static const int needed[] = { 2, 0, 2, 1, 0 };
	Method m = (Method)(intptr_t)userdata;
	error->error = GDEXTENSION_CALL_OK;
	if (count != needed[m]) {
		error->error = count < needed[m] ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS : GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS;
		error->expected = needed[m];
		return;
	}
	if (m == ARM) {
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
	int64_t number = 0;
	if (m == START || m == FORGET) {
		g_to_int(&number, (GDExtensionVariantPtr)args[0]);
	}
	if (m == FORGET) {
		const void *raw[] = { &number };
		do_ptrcall(userdata, self, raw, nullptr);
		return;
	}
	Str out("");
	if (m == START) {
		uint8_t folder[8];
		g_to_string(folder, (GDExtensionVariantPtr)args[1]);
		const void *raw[] = { &number, folder };
		do_ptrcall(userdata, self, raw, out.data);
		g_string_free(folder);
	} else {
		do_ptrcall(userdata, self, nullptr, out.data);
	}
	g_from_string(ret, out.data);
}

GDExtensionObjectPtr create_instance(void *, GDExtensionBool) {
	Name parent("RefCounted"), self("MathdotUpscalerBridge");
	GDExtensionObjectPtr object = g_construct(parent.data);
	g_set_instance(object, self.data, object);
	return object;
}
void free_instance(void *, GDExtensionClassInstancePtr) {}

void add_method(const char *name, Method m, std::vector<GDExtensionVariantType> types, GDExtensionVariantType returns) {
	Name class_name("MathdotUpscalerBridge"), method_name(name), blank("");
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
	Name class_name("MathdotUpscalerBridge"), parent("RefCounted");
	GDExtensionClassCreationInfo5 info = {};
	info.is_exposed = 1;
	info.create_instance_func = create_instance;
	info.free_instance_func = free_instance;
	((GDExtensionInterfaceClassdbRegisterExtensionClass5)g_get("classdb_register_extension_class5"))(g_library, class_name.data, parent.data, &info);
	add_method("start", START, { GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING }, GDEXTENSION_VARIANT_TYPE_STRING);
	add_method("versions", VERSIONS, {}, GDEXTENSION_VARIANT_TYPE_STRING);
	add_method("arm", ARM, { GDEXTENSION_VARIANT_TYPE_PACKED_INT64_ARRAY, GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY }, GDEXTENSION_VARIANT_TYPE_BOOL);
	add_method("forget", FORGET, { GDEXTENSION_VARIANT_TYPE_INT }, GDEXTENSION_VARIANT_TYPE_NIL);
	add_method("status", STATUS, {}, GDEXTENSION_VARIANT_TYPE_STRING);
}

void deinitialize(void *, GDExtensionInitializationLevel level) {
	if (level != GDEXTENSION_INITIALIZATION_SCENE) {
		return;
	}
	Name class_name("MathdotUpscalerBridge");
	((GDExtensionInterfaceClassdbUnregisterExtensionClass)g_get("classdb_unregister_extension_class"))(g_library, class_name.data);
	// FSR's own memory and the hooks stay until the program ends, just after this: Godot is
	// still closing its card work here, and freeing under it would crash.
	HMODULE self = nullptr;
	GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCWSTR)&deinitialize, &self);
}

} // namespace

extern "C" __declspec(dllexport) GDExtensionBool mathdot_upscaler_init(GDExtensionInterfaceGetProcAddress get, GDExtensionClassLibraryPtr library, GDExtensionInitialization *init) {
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
