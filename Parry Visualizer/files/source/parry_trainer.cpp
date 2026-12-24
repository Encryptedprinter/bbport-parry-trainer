// SPDX-License-Identifier: GPL-2.0-or-later
// Parry Visualizer for bbport: the ReShade add-on. Each frame it reads, in the game's memory (never writes there):
//   the locked-on enemy   the lock-on manager [0x553E860]: live candidates from +0x08 (next +0x80), +0x00 the lock-on
//                         point, +0x88 the character (+0x64 its handle), +0x90 flags (0x20 = the locked-on one)
//   the parry window      scripts/parry_trainer.py's hook notes the characters that get SpEffect 50 ("can be broken by a
//                         gunshot"); the enemy's own effect list [chr + 0x1C8] + 0x08 tells how long it lasts
//   the camera            [0x553E8F8] +0x08: right +0x10, up +0x20, forward +0x30, position +0x40, field of view +0x50
// and gives ParryTrainer.fx its uniform ParryState. It opens no files and no connections.
// Build: build.cmd (ReShade 6.8 add-on headers in include\).

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cmath>
#include <cstdint>
#include <cstring>
#include "reshade.hpp"

extern "C" __declspec(dllexport) const char *NAME = "Parry Visualizer";
extern "C" __declspec(dllexport) const char *DESCRIPTION = "Shows when the locked-on enemy can be parried by a shot (Parry Visualizer for bbport).";

namespace
{
    constexpr uintptr_t MARKER_VA = 0x50D80D0, CODE_VA = 0x50D80E0;      // scripts/parry_trainer.py
    constexpr uintptr_t PARRY_SEQ_VA = 0x56D3FD4, PARRY_RING_VA = 0x56D3FD8;
    constexpr uintptr_t LOCK_MANAGER_VA = 0x553E860, WORLD_CHR_MAN_VA = 0x553E878, CAMERA_MANAGER_VA = 0x553E8F8;
    constexpr size_t PAGE_OFFSET = MARKER_VA & 0xFFF;
    const char MARKER[16] = "BBPORT-PARRY-01";
    const unsigned char CODE_START[4] = {0x83, 0xfe, 0x32, 0x75};
    // SpEffectParam row 50 (and 51, 55, 56, 60): its first 0x40 bytes.
    const unsigned char ROW50[0x40] = {
        0xff, 0xff, 0xff, 0xff, 0x00, 0x00, 0x80, 0xbf, 0x8f, 0xc2, 0xf5, 0x3c, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f,
        0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f,
        0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f, 0x00, 0x00, 0x80, 0x3f};
    uintptr_t g_row50 = 0;

    uintptr_t g_image = 0;
    ULONGLONG g_next_scan = 0;
    uint32_t g_seen_seq = 0;
    bool g_seq_init = false;
    ULONGLONG g_last_window = 0;

    bool executable(DWORD protect)
    {
        if (protect & (PAGE_GUARD | PAGE_NOACCESS))
            return false;
        return (protect & (PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY)) != 0;
    }

    // Checks one candidate page; SEH in its own function (no C++ objects here).
    uintptr_t check_page(uintptr_t page)
    {
        __try
        {
            const char *at = reinterpret_cast<const char *>(page + PAGE_OFFSET);
            if (std::memcmp(at, MARKER, 16) != 0)
                return 0;
            const uintptr_t base = page + PAGE_OFFSET - MARKER_VA;
            if (std::memcmp(reinterpret_cast<const void *>(base + CODE_VA), CODE_START, 4) != 0)
                return 0;
            return base;
        }
        __except (EXCEPTION_EXECUTE_HANDLER)
        {
            return 0;
        }
    }

    // Reads size bytes at a game address (a pointer in the game's memory or image + VA); false on a fault.
    bool peek(uintptr_t address, void *out, size_t size)
    {
        if (address < 0x10000)
            return false;
        __try
        {
            std::memcpy(out, reinterpret_cast<const void *>(address), size);
            return true;
        }
        __except (EXCEPTION_EXECUTE_HANDLER)
        {
            return false;
        }
    }

    template <typename T>
    bool get(uintptr_t address, T &out) { return peek(address, &out, sizeof(T)); }

    void find_game()
    {
        SYSTEM_INFO si;
        GetSystemInfo(&si);
        uintptr_t p = reinterpret_cast<uintptr_t>(si.lpMinimumApplicationAddress);
        const uintptr_t end = reinterpret_cast<uintptr_t>(si.lpMaximumApplicationAddress);
        MEMORY_BASIC_INFORMATION mbi;
        while (p < end && VirtualQuery(reinterpret_cast<void *>(p), &mbi, sizeof(mbi)))
        {
            const uintptr_t base = reinterpret_cast<uintptr_t>(mbi.BaseAddress), next = base + mbi.RegionSize;
            if (mbi.State == MEM_COMMIT && executable(mbi.Protect))
                for (uintptr_t page = base; page + 0x1000 <= next; page += 0x1000)
                    if (const uintptr_t image = check_page(page))
                    {
                        uint32_t seq;
                        if (get(image + PARRY_SEQ_VA, seq))
                        {
                            g_image = image;
                            return;
                        }
                    }
            if (next <= p)
                break;
            p = next;
        }
    }

    struct parry_view
    {
        int32_t handle = -1;
        int effects = 0;
        uintptr_t proxy = 0;
        bool has50 = false;
        uintptr_t chr = 0;
        float point[4] = {};
        bool found = false, chosen_flag = false, window = false, on_screen = false;
        float cam[4] = {}, fov = 0.0f, depth = 0.0f, sx = 0.0f, sy = 0.0f;
        uint32_t seq = 0;
    };

    float dot3(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

    // A character from its handle (the game's own lookup, as the Enemy Control patch does it).
    uintptr_t character(int32_t handle)
    {
        uintptr_t manager = 0, sizes = 0, table = 0, entries = 0, chr = 0;
        int32_t chunks = 0, count = 0;
        if (handle < 0 || !get(g_image + WORLD_CHR_MAN_VA, manager) || !get(manager + 0x08, sizes) || !get(sizes + 0x18, chunks))
            return 0;
        const uint32_t chunk = (uint32_t(handle) >> 14) & 0x3F;
        if (int32_t(chunk) >= chunks + 2 || !get(manager + 0x850 + chunk * 8, table) || !table || !get(table, count))
            return 0;
        const int32_t index = handle & 0x3FFF;
        if (index >= count || !get(table + 8, entries) || !entries || !get(entries + uintptr_t(index) * 0x38, chr))
            return 0;
        return chr;
    }

    // Calls f(entry, row) for each active effect on a character; stops when f returns true.
    template <typename F>
    bool each_effect(uintptr_t chr, int &count, F f)
    {
        uintptr_t module = 0, entry = 0;
        if (!chr || !get(chr + 0x1C8, module) || !module || !get(module + 0x08, entry))
            return false;
        for (int i = 0; i < 256 && entry; i++)
        {
            uint32_t flags = 0;
            uintptr_t row = 0;
            count++;
            if (get(entry + 0x1C, flags) && !(flags & 0x800C0003) && get(entry + 0x48, row) && row && f(entry, row))
                return true;
            if (!get(entry + 0x58, entry))
                break;
        }
        return false;
    }

    void read_parry(parry_view &v, float head_height, float aspect)
    {
        uintptr_t manager = 0;
        if (!get(g_image + LOCK_MANAGER_VA, manager))
            return;

        // The locked-on enemy: the live candidate flagged 0x20.
        uintptr_t node = 0, chosen = 0;
        get(manager + 0x08, node);
        for (int i = 0; i < 128 && node; i++)
        {
            uint8_t flags = 0;
            get(node + 0x90, flags);
            if ((flags & 0x20) && !chosen)
                chosen = node;
            if (!get(node + 0x80, node))
                break;
        }
        if (!chosen)
            return;
        v.chosen_flag = true;
        get(chosen + 0x88, v.proxy);
        get(v.proxy + 0x64, v.handle);
        v.chr = character(v.handle);
        v.found = v.proxy != 0 && peek(chosen, v.point, sizeof(v.point));
        if (!v.found)
            return;

        // SpEffect 50 put on someone since the last frame: learn its row (once), and note the locked-on
        // enemy getting it.
        if (get(g_image + PARRY_SEQ_VA, v.seq))
        {
            if (!g_seq_init)
            {
                g_seen_seq = v.seq;
                g_seq_init = true;
            }
            const uint32_t fresh = v.seq - g_seen_seq;
            for (uint32_t k = 0; k < fresh && k < 4; k++)
            {
                uintptr_t chr = 0;
                if (!get(g_image + PARRY_RING_VA + ((v.seq - k) & 3) * 8, chr) || !chr)
                    continue;
                if (chr == v.chr)
                    g_last_window = GetTickCount64();
                if (!g_row50)
                {
                    int n = 0;
                    each_effect(chr, n, [](uintptr_t, uintptr_t row) {
                        unsigned char head[0x40];
                        if (peek(row, head, sizeof(head)) && std::memcmp(head, ROW50, sizeof(head)) == 0)
                        {
                            g_row50 = row;
                            return true;
                        }
                        return false;
                    });
                }
            }
            g_seen_seq = v.seq;
        }
        if (g_row50)
            v.has50 = each_effect(v.chr, v.effects, [](uintptr_t, uintptr_t row) { return row == g_row50; });
        v.window = v.has50 || (g_last_window != 0 && GetTickCount64() - g_last_window < 80);

        // On screen: the camera's own frame (the locked-on enemy is in front of it).
        uintptr_t cameras = 0, camera = 0;
        float right[4], up[4], forward[4];
        if (!get(g_image + CAMERA_MANAGER_VA, cameras) || !get(cameras + 0x08, camera) ||
            !peek(camera + 0x10, right, 16) || !peek(camera + 0x20, up, 16) ||
            !peek(camera + 0x30, forward, 16) || !peek(camera + 0x40, v.cam, 16) || !get(camera + 0x50, v.fov))
            return;
        const float world[3] = {v.point[0], v.point[1] + head_height, v.point[2]};
        const float rel[3] = {world[0] - v.cam[0], world[1] - v.cam[1], world[2] - v.cam[2]};
        v.depth = dot3(rel, forward);
        const float depth = std::fabs(v.depth);
        if (depth < 0.05f || !(v.fov > 0.1f && v.fov < 3.0f))
            return;
        const float t = std::tan(v.fov * 0.5f);
        v.sx = 0.5f + 0.5f * dot3(rel, right) / (depth * t * aspect);
        v.sy = 0.5f - 0.5f * dot3(rel, up) / (depth * t);
        v.on_screen = v.sx > -0.1f && v.sx < 1.1f && v.sy > -0.1f && v.sy < 1.1f;
    }

    void on_begin_effects(reshade::api::effect_runtime *runtime, reshade::api::command_list *,
                          reshade::api::resource_view, reshade::api::resource_view)
    {
        if (!g_image)
        {
            const ULONGLONG now = GetTickCount64();
            if (now >= g_next_scan)
            {
                g_next_scan = now + 2000;                 // the game maps its image early; look every 2 s until then
                find_game();
            }
        }
        const reshade::api::effect_uniform_variable state = runtime->find_uniform_variable("ParryTrainer.fx", "ParryState");
        if (state.handle == 0)
            return;
        parry_view v;
        float shown = 0.0f;
        if (g_image)
        {
            float height = 0.75f;
            const reshade::api::effect_uniform_variable h = runtime->find_uniform_variable("ParryTrainer.fx", "GemHeight");
            if (h.handle != 0)
                runtime->get_uniform_value_float(h, &height, 1);
            uint32_t width = 16, tall = 9;
            runtime->get_screenshot_width_and_height(&width, &tall);
            read_parry(v, height, tall ? float(width) / float(tall) : 16.0f / 9.0f);
            if (v.found && v.on_screen)
                shown = v.window ? 2.0f : 1.0f;
        }
        runtime->set_uniform_value_float(state, v.sx, v.sy, shown);
    }
}

BOOL APIENTRY DllMain(HMODULE module, DWORD reason, LPVOID)
{
    if (reason == DLL_PROCESS_ATTACH)
    {
        if (!reshade::register_addon(module))
            return FALSE;
        reshade::register_event<reshade::addon_event::reshade_begin_effects>(on_begin_effects);
    }
    else if (reason == DLL_PROCESS_DETACH)
        reshade::unregister_addon(module);
    return TRUE;
}
