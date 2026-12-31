// Read-only Vulkan capability query. No logical device, render, or shader dispatch.
#include <vulkan/vulkan.h>
#include <cstdio>
#include <vector>
#include <algorithm>
#include <cstring>
int main(){
 VkApplicationInfo ai{VK_STRUCTURE_TYPE_APPLICATION_INFO}; ai.apiVersion=VK_API_VERSION_1_1;
 VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ci.pApplicationInfo=&ai;
 VkInstance instance=VK_NULL_HANDLE;
 if(vkCreateInstance(&ci,nullptr,&instance)!=VK_SUCCESS)return 1;
 uint32_t n=0;vkEnumeratePhysicalDevices(instance,&n,nullptr);
 std::vector<VkPhysicalDevice> ds(n);vkEnumeratePhysicalDevices(instance,&n,ds.data());
 auto getRates=(PFN_vkGetPhysicalDeviceFragmentShadingRatesKHR)vkGetInstanceProcAddr(instance,"vkGetPhysicalDeviceFragmentShadingRatesKHR");
 for(auto d:ds){
  VkPhysicalDeviceProperties basic{};vkGetPhysicalDeviceProperties(d,&basic);
  uint32_t count=0;vkEnumerateDeviceExtensionProperties(d,nullptr,&count,nullptr);
  std::vector<VkExtensionProperties> extensions(count);vkEnumerateDeviceExtensionProperties(d,nullptr,&count,extensions.data());
  bool has=false;for(auto&e:extensions)has|=std::strcmp(e.extensionName,VK_KHR_FRAGMENT_SHADING_RATE_EXTENSION_NAME)==0;
  if(!has){std::printf("adapter=%s no_fragment_shading_rate\n",basic.deviceName);continue;}
  VkPhysicalDeviceFragmentShadingRateFeaturesKHR fsr{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADING_RATE_FEATURES_KHR};
  VkPhysicalDeviceFeatures2 feat{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};feat.pNext=&fsr;vkGetPhysicalDeviceFeatures2(d,&feat);
  VkPhysicalDeviceFragmentShadingRatePropertiesKHR fsp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADING_RATE_PROPERTIES_KHR};
  VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};props.pNext=&fsp;vkGetPhysicalDeviceProperties2(d,&props);
  auto lo=fsp.minFragmentShadingRateAttachmentTexelSize, hi=fsp.maxFragmentShadingRateAttachmentTexelSize;
  unsigned x=std::max(lo.width,std::min(16u,hi.width)),y=std::max(lo.height,std::min(16u,hi.height));
  bool rates[7]={};bool msaa[4]={};
  if(getRates){uint32_t nr=0;if(getRates(d,&nr,nullptr)==VK_SUCCESS){
    std::vector<VkPhysicalDeviceFragmentShadingRateKHR> rs(nr);for(auto&r:rs)r.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FRAGMENT_SHADING_RATE_KHR;
    if(getRates(d,&nr,rs.data())==VK_SUCCESS){
      const unsigned widths[]={1,1,2,2,2,4,4},heights[]={1,2,1,2,4,2,4};
      for(auto&r:rs)for(int i=0;i<7;++i)if(r.fragmentSize.width==widths[i]&&r.fragmentSize.height==heights[i]){
        rates[i]=(r.sampleCounts&VK_SAMPLE_COUNT_1_BIT)!=0;if(i<4)msaa[i]=(r.sampleCounts&VK_SAMPLE_COUNT_4_BIT)!=0;
      }
    }
  }}
  std::printf("adapter=%s vendor=0x%04x device=0x%04x attachment=%u tile=%ux%u min=%ux%u max=%ux%u base=%u additional=%u msaa4base=%u\n",
   basic.deviceName,basic.vendorID,basic.deviceID,(unsigned)fsr.attachmentFragmentShadingRate,x,y,lo.width,lo.height,hi.width,hi.height,
   (unsigned)(rates[0]&&rates[1]&&rates[2]&&rates[3]),(unsigned)(rates[4]&&rates[5]&&rates[6]),(unsigned)(msaa[0]&&msaa[1]&&msaa[2]&&msaa[3]));
 }
 vkDestroyInstance(instance,nullptr);return 0;
}
