import ctypes as C,json
class App(C.Structure):_fields_=[('sType',C.c_uint32),('pNext',C.c_void_p),('pApplicationName',C.c_char_p),('applicationVersion',C.c_uint32),('pEngineName',C.c_char_p),('engineVersion',C.c_uint32),('apiVersion',C.c_uint32)]
class Create(C.Structure):_fields_=[('sType',C.c_uint32),('pNext',C.c_void_p),('flags',C.c_uint32),('pApplicationInfo',C.POINTER(App)),('enabledLayerCount',C.c_uint32),('ppEnabledLayerNames',C.c_void_p),('enabledExtensionCount',C.c_uint32),('ppEnabledExtensionNames',C.c_void_p)]
v=C.CDLL('libvulkan.so.1');v.vkCreateInstance.argtypes=[C.POINTER(Create),C.c_void_p,C.POINTER(C.c_void_p)];v.vkCreateInstance.restype=C.c_int32
a=App(0,None,b'Isolated CPU software capability check',1,None,0,(1<<22)|(2<<12));ci=Create(1,None,0,C.pointer(a),0,None,0,None);inst=C.c_void_p()
rc=v.vkCreateInstance(C.byref(ci),None,C.byref(inst));out={'vkCreateInstance':rc,'devices':[]}
if rc==0:
 v.vkEnumeratePhysicalDevices.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.c_void_p];v.vkEnumeratePhysicalDevices.restype=C.c_int32
 n=C.c_uint32();v.vkEnumeratePhysicalDevices(inst,C.byref(n),None);arr=(C.c_void_p*n.value)();v.vkEnumeratePhysicalDevices(inst,C.byref(n),arr)
 v.vkGetPhysicalDeviceProperties.argtypes=[C.c_void_p,C.c_void_p]
 for h in arr:
  b=C.create_string_buffer(4096);v.vkGetPhysicalDeviceProperties(h,b);u=(C.c_uint32*5).from_buffer_copy(b.raw[:20]);name=b.raw[20:276].split(b'\0')[0].decode(errors='replace');out['devices'].append({'name':name,'apiVersion':int(u[0]),'driverVersion':int(u[1]),'vendorID':int(u[2]),'deviceID':int(u[3]),'deviceType':int(u[4])})
 v.vkDestroyInstance.argtypes=[C.c_void_p,C.c_void_p];v.vkDestroyInstance(inst,None)
print(json.dumps(out,indent=2))
