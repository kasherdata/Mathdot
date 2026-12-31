# Actual observed cloud software Vulkan/display attempt

The prior isolated cloud scratch reset during reconnect before raw software logs could be committed. This is an explicit receipt transcribed from actual tool outputs already observed, not a recovered file or a new test. Final native headless scene/projection logs were rerun and archived after reconnect.

Official Debian trixie amd64 mesa-vulkan-drivers 25.0.7-2+deb13u1 and xvfb 21.1.16-1.3+deb13u4 package download pages published hashes caf2f7d296b7522efe74e40a74bce762a3ce84c33b53b5e54e1248ac2e0a13a5 and 893d87bf159b6de077a929fc796a73c39f837d45310b2076e3eeebebb80552b6. Both direct deb.debian.org HTTPS downloads passed sha256sum -c, extracted under isolated scratch via dpkg-deb -x; no system install or owner PC. ldd on extracted libvulkan_lvp.so and Xvfb reported no missing dependencies. Standalone vulkan_probe.py with local LD_LIBRARY_PATH and VK_ICD_FILENAMES to extracted lvp_icd.json actually returned:
```json
{
  "vkCreateInstance": 0,
  "devices": [
    {
      "name": "llvmpipe (LLVM 19.1.7, 256 bits)",
      "apiVersion": 4210993,
      "driverVersion": 1,
      "vendorID": 65541,
      "deviceID": 0,
      "deviceType": 4
    }
  ]
}
```
This is software Vulkan instance/device enumeration, not a native Godot graphics device or screenshot.

Actual isolated Xvfb :96 -screen 0 1280x720x24 -nolisten tcp -ac -noreset failed before Godot graphical startup, including one ordinary retry after creating missing /tmp/.X11-unix directory. Observed same fatal message:
```text
_XSERVTransSocketOpenCOTSServer: Unable to open socket for local
_XSERVTransOpen: transport open failed for local/539b23eb4d0b:96
_XSERVTransMakeAllCOTSServerListeners: failed to open listener for local
_XSERVTransSocketOpenCOTSServer: Unable to open socket for unix
_XSERVTransOpen: transport open failed for unix/539b23eb4d0b:96
_XSERVTransMakeAllCOTSServerListeners: failed to open listener for unix
(EE) 
Fatal server error:
(EE) Cannot establish any listening sockets - Make sure an X server isn't already running(EE) 
```
No network listener or socket workaround attempted. No actual graphical render. Godot --headless uses dummy renderer even when method label forward_plus; adapter name/vendor/API empty. We stopped the display attempt and did not add any advanced shader candidate.