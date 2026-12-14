# Adreno740-D3D11-DXVK

> [!CAUTION]
> **分发声明：请勿将本项目及其发布文件发布或转载至酷安，严禁使用任何中国的网盘进行分发。**

Pure-DXVK WDDM Direct3D 11 User-Mode Display Driver bridge (`adreno740_d3d11umd.dll` ARM64X hybrid + `adreno740_d3d11umd_x86.dll` x86 WOW64) and Qualcomm Iris VPU D3D11VA hardware video decode/encode bridge for Qualcomm Adreno 732 (SM7675) and Adreno 740 (SM8550) on Windows 11 ARM64.

On Xiaomi Pad 7, use the SM7675 Iris driver and matching Adreno 732 KMD and Mesa ICD. The video DDI queries `IOCTL_IRIS_GET_INFO` and uses the reported codec mask for profiles, formats, configurations, capability queries and decoder creation. It retries after a transient power transition. The Pad 7 exposes H.264, HEVC and VP9 decoding. The AV1 opt-in remains available on hardware that reports AV1. Both builds retain the shared driver filenames.

## Architecture & Current Implementation

Bridges Windows D3D10/D3D11 WDDM DDI calls (`OpenAdapter10_2`) directly to **DXVK** running on top of Mesa 27.0 Turnip Vulkan 1.4 ([`SharkyWoA/Adreno740-UMD-Mesa`](https://github.com/SharkyWoA/Adreno740-UMD-Mesa)) and our WDDM 2.7 KMD ([`SharkyWoA/Adreno740-KMD`](https://github.com/SharkyWoA/Adreno740-KMD)):

- **`a740_adapter.c`, `a740_device.c`, `a740_resource.c`, `a740_dxgi.c`**: Adreno 740 WDDM DDI implementation, zero-copy WDDM shared-resource / DWM / DXGI SwapChain interop, paced present fencing, and GPU blit/rotation
- **`a740_dxvk.cpp`, `a740_vk_bootstrap.c`, `apply_dxvk_adreno740.py`**: DXVK UMD bootstrap, Turnip Vulkan ICD integration, and Adreno 740 DXVK patches (including `SV_Coverage` TIR emulation for D2D/WPF/WinUI and `TU_DEBUG=nocb` default)
- **`a740_d11_video.cpp`, `iris_bitstream_norm.h`, `win_iris_ioctl.h`**: Hardware D3D11VA video decode/encode bridge forwarding directly to [`SharkyWoA/QcomIris`](https://github.com/SharkyWoA/QcomIris)
- **`Makefile`**: Builds both ARM64X hybrid (`adreno740_d3d11umd.dll`) and x86 WOW64 (`adreno740_d3d11umd_x86.dll`) UMDs

## DXVK & Upstream Credits

This D3D11 UMD implementation is built using and adapted from the following open-source projects:

- **DXVK** ([`doitsujin/dxvk`](https://github.com/doitsujin/dxvk) and the WDDM UMD branch [`anonymix007/dxvk` (`umd`)](https://github.com/anonymix007/dxvk/tree/umd)) — Vulkan-based Direct3D 11 translation layer (zlib License)
- **Droid-VM / virtio-d3d11** (`Droid-VM/virtio-d3d11`) — WDDM D3D11 UMD architecture adapted for Qualcomm Adreno 740 under AGPL-3.0-or-later
- **Triton** (`thirdparty/triton/*`, Turing Software LLC) — Common D3D10/D3D11 WDDM DDI translation layer (MIT License)
- **VMware `winddk_compat.h`** (`include/winddk/winddk_compat.h`) — WDK header compatibility definitions (MIT License)

See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) for preserved third-party license details.

## Repository Integration

Linked into [`SharkyWoA/SharkyWoA-sheng`](https://github.com/SharkyWoA/SharkyWoA-sheng) as a git submodule at `drivers/adreno740/umd/d3d11`.

## License

This project is free software: you can redistribute it and/or modify it under the terms of the **GNU Affero General Public License** as published by the Free Software Foundation, either **version 3** of the License, or (at your option) any later version (`AGPL-3.0-or-later`).

This program is distributed in the hope that it will be useful, but **WITHOUT ANY WARRANTY**; without even the implied warranty of **MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE**. See the [LICENSE](LICENSE) file for the full GNU Affero General Public License v3.0 text.
