#!/usr/bin/env python3
"""Run the DXVK resource error, paging and retirement paths against host callbacks."""
import os
from pathlib import Path
import subprocess
import tempfile


def main() -> None:
    source = (Path(__file__).resolve().parents[1] / "a740_resource.c").read_text()
    functions = []
    for name in ("void a740_evict", "static HRESULT a740_ensure_paging_queue_locked",
                 "HRESULT a740_make_resident", "static HRESULT a740_shared_image_error",
                 "void a740_reap_retired_vk"):
        start = source.index(name + "(")
        functions.append(source[start:source.index("\n}", start) + 2])
    with tempfile.TemporaryDirectory() as folder:
        binary = Path(folder) / "shared"
        subprocess.run([os.environ.get("CC", "clang"), "-std=c11", "-Wall", "-Wextra", "-Werror",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-O1",
                        "-x", "c", "-", "-o", binary], input=MODEL.replace(
                            "/* resources */", "\n".join(functions)), text=True, check=True)
        subprocess.run([binary], check=True)


MODEL = r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>

typedef int32_t BOOL, HRESULT;
typedef uint32_t D3DKMT_HANDLE, DWORD;
typedef uint64_t UINT64;
typedef enum { VK_ERROR_OUT_OF_HOST_MEMORY, VK_ERROR_OUT_OF_DEVICE_MEMORY,
               VK_ERROR_DEVICE_LOST, VK_ERROR_INVALID_EXTERNAL_HANDLE, VK_ERROR_UNKNOWN } VkResult;
#define TRUE 1
#define FALSE 0
#define S_OK 0
#define S_FALSE 1
#define E_PENDING (-1)
#define E_FAIL (-2)
#define E_INVALIDARG (-3)
#define E_OUTOFMEMORY (-4)
#define FAILED(hr) ((hr) < 0)
#define A740_ERR(...) ((void)0)
#define A740_WARN(...) ((void)0)
#define A740_INFO(...) ((void)0)
#define VK_NULL_HANDLE 0
#define D3DDDI_PAGINGQUEUE_PRIORITY_NORMAL 0
#define ID3D11Fence_GetCompletedValue(f) (*(f))
typedef struct {
    unsigned Priority, hPagingQueue, hSyncObject, PhysicalAdapterIndex;
    uint64_t *FenceValueCPUVirtualAddress;
} D3DDDICB_CREATEPAGINGQUEUE;
typedef struct {
    unsigned hPagingQueue, NumAllocations, *AllocationList;
    struct { unsigned MustSucceed, CantTrimFurther; } Flags;
    uint64_t PagingFenceValue;
} D3DDDI_MAKERESIDENT;
typedef struct { unsigned NumAllocations, *AllocationList; } D3DDDICB_EVICT;
typedef struct {
    unsigned ObjectCount, *ObjectHandleArray;
    uint64_t *FenceValueArray;
} D3DDDICB_WAITFORSYNCHRONIZATIONOBJECTFROMCPU;
typedef struct Node {
    struct Node *next;
    uint64_t fence_value;
    int vk_image, vk_memory;
} A740D11RetiredVk;
typedef struct {
    struct {
        unsigned hPagingQueue;
        int presentLockInit, kmCtxLock, PagingQueueTried;
        uint64_t *pPresentFence;
        volatile const uint64_t *PagingFenceVa;
        struct { int handle; } hRTDevice;
        struct {
            HRESULT (*pfnCreatePagingQueueCb)(int, D3DDDICB_CREATEPAGINGQUEUE *);
            HRESULT (*pfnMakeResidentCb)(int, D3DDDI_MAKERESIDENT *);
            HRESULT (*pfnWaitForSynchronizationObjectFromCpuCb)(
                int, D3DDDICB_WAITFORSYNCHRONIZATIONOBJECTFROMCPU *);
            HRESULT (*pfnEvictCb)(int, D3DDDICB_EVICT *);
        } KTCallbacks;
    } base;
    int retire_lock_init, retire_lock, vk_dev;
    unsigned hPagingSyncObj, retired_count;
    A740D11RetiredVk *retired_head, *retired_tail;
    void (*vk_DestroyImage)(int, int, void *);
    void (*vk_FreeMemory)(int, int, void *);
} A740D11Device;
static uint32_t ticks;
static DWORD GetTickCount(void) { return ticks++; }
static void Sleep(unsigned ms) { assert(!ms); }
static void EnterCriticalSection(int *lock) { assert(!(*lock)++); }
static void LeaveCriticalSection(int *lock) { assert((*lock)-- == 1); }
/* resources */
static int creates, refs, wait_result, request_result = E_PENDING, freed;
static HRESULT create(int h, D3DDDICB_CREATEPAGINGQUEUE *q) {
    assert(h == 2);
    if (++creates == 1) return S_OK; /* no queue handle */
    q->hPagingQueue = 9;
    q->hSyncObject = 11;
    return S_OK;
}
static HRESULT resident(int h, D3DDDI_MAKERESIDENT *r) {
    assert(h == 2 && r->hPagingQueue == 9 && r->NumAllocations == 1 && *r->AllocationList == 3);
    if (request_result == E_PENDING || request_result == S_OK) assert(++refs == 1);
    r->PagingFenceValue = 88;
    return request_result;
}
static HRESULT evict(int h, D3DDDICB_EVICT *r) {
    assert(h == 2 && r->NumAllocations == 1 && *r->AllocationList == 3 && --refs == 0);
    return S_OK;
}
static HRESULT wait_cpu(int h, D3DDDICB_WAITFORSYNCHRONIZATIONOBJECTFROMCPU *w) {
    assert(h == 2 && w->ObjectCount == 1 && *w->ObjectHandleArray == 11 && *w->FenceValueArray == 88);
    return wait_result;
}
static void destroy(int h, int image, void *p) {
    assert(h == 0 && !p);
    freed |= 1 << image;
}
int main(void) {
    assert(a740_shared_image_error(VK_ERROR_INVALID_EXTERNAL_HANDLE) == E_INVALIDARG);
    assert(a740_shared_image_error(VK_ERROR_OUT_OF_HOST_MEMORY) == E_OUTOFMEMORY);
    assert(a740_shared_image_error(VK_ERROR_OUT_OF_DEVICE_MEMORY) == E_OUTOFMEMORY);
    assert((uint32_t)a740_shared_image_error(VK_ERROR_DEVICE_LOST) == 0x887a0005u);
    assert(a740_shared_image_error(VK_ERROR_UNKNOWN) == E_FAIL);
    A740D11Device d = {0};
    d.base.hRTDevice.handle = 2;
    d.base.presentLockInit = 1;
    d.base.KTCallbacks.pfnMakeResidentCb = resident;
    d.base.KTCallbacks.pfnEvictCb = evict;
    assert(a740_make_resident(&d, 3) == S_OK && !d.base.PagingQueueTried && !refs);
    d.base.KTCallbacks.pfnCreatePagingQueueCb = create;
    assert(a740_make_resident(&d, 3) == E_FAIL && !refs);
    assert(a740_make_resident(&d, 3) == E_FAIL && creates == 1);
    d.base.PagingQueueTried = 0;
    assert(a740_make_resident(&d, 3) == E_FAIL && creates == 2 && !refs);
    uint64_t fence = 0;
    d.base.PagingFenceVa = &fence;
    assert(a740_make_resident(&d, 3) == E_FAIL && ticks >= 2000 && !refs);
    fence = 88;
    assert(a740_make_resident(&d, 3) == S_OK && refs == 1);
    a740_evict(&d, 3);
    d.base.KTCallbacks.pfnWaitForSynchronizationObjectFromCpuCb = wait_cpu;
    wait_result = E_INVALIDARG;
    assert(a740_make_resident(&d, 3) == E_INVALIDARG && !refs);
    wait_result = S_OK;
    assert(a740_make_resident(&d, 3) == S_OK && refs == 1);
    a740_evict(&d, 3);
    request_result = E_FAIL;
    assert(a740_make_resident(&d, 3) == E_FAIL && !refs && !d.base.kmCtxLock);

    d.retire_lock_init = 1;
    d.base.pPresentFence = &fence;
    d.vk_DestroyImage = destroy;
    uint64_t signals[] = {0, 88, 89, 22};
    for (unsigned i = 0; i < 4; ++i) {
        A740D11RetiredVk *node = calloc(1, sizeof(*node));
        assert(node);
        node->vk_image = i + 1;
        node->fence_value = signals[i];
        if (d.retired_tail) d.retired_tail->next = node;
        else d.retired_head = node;
        d.retired_tail = node;
        ++d.retired_count;
    }
    a740_reap_retired_vk(&d, FALSE);
    assert(freed == 20 && d.retired_count == 2 && d.retired_tail->vk_image == 3);
    ++fence;
    a740_reap_retired_vk(&d, FALSE);
    assert(freed == 28 && d.retired_count == 1 && d.retired_head == d.retired_tail);
    a740_reap_retired_vk(&d, TRUE);
    assert(freed == 30 && !d.retired_count && !d.retired_head && !d.retired_tail);
    puts("PASS: DXVK import errors, residency callback failures and zero-fence retirement");
    return 0;
}
"""

if __name__ == "__main__":
    main()
