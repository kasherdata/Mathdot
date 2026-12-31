// Read-only capability query. No window, render, or shader dispatch.
#include <windows.h>
#include <dxgi1_6.h>
#include <d3d12.h>
#include <wrl/client.h>
#include <cstdio>
#include <cwchar>
using Microsoft::WRL::ComPtr;
int main() {
  ComPtr<IDXGIFactory6> factory;
  HRESULT hr=CreateDXGIFactory2(0,IID_PPV_ARGS(&factory));
  if(FAILED(hr)) return 1;
  for(UINT i=0;;++i) {
    ComPtr<IDXGIAdapter1> a;
    hr=factory->EnumAdapters1(i,&a);
    if(hr==DXGI_ERROR_NOT_FOUND) break;
    if(FAILED(hr)) return 2;
    DXGI_ADAPTER_DESC1 d={}; if(FAILED(a->GetDesc1(&d))) return 3;
    if(d.Flags&DXGI_ADAPTER_FLAG_SOFTWARE) continue;
    ComPtr<ID3D12Device> dev;
    if(FAILED(D3D12CreateDevice(a.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&dev)))) continue;
    D3D12_FEATURE_DATA_D3D12_OPTIONS6 o={};
    hr=dev->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS6,&o,sizeof(o));
    if(FAILED(hr)) { wprintf(L"adapter=%ls options6 unavailable\n",d.Description); continue; }
    wprintf(L"adapter=%ls vendor=0x%04x device=0x%04x luid=%08x:%08x tier=%u tile=%u additional=%u\n",
      d.Description,d.VendorId,d.DeviceId,(unsigned)d.AdapterLuid.HighPart,(unsigned)d.AdapterLuid.LowPart,
      (unsigned)o.VariableShadingRateTier,(unsigned)o.ShadingRateImageTileSize,(unsigned)o.AdditionalShadingRatesSupported);
  }
  return 0;
}