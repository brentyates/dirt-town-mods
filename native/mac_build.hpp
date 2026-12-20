#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>

namespace prairie {
inline bool supported(const mach_header* header) {
    if (!header || header->magic!=MH_MAGIC_64 || header->cputype!=CPU_TYPE_ARM64 ||
        header->filetype!=MH_EXECUTE) return false;
    const auto* p=reinterpret_cast<const unsigned char*>(header)+sizeof(mach_header_64);
    auto left=header->sizeofcmds;
    for (unsigned i=0; i<header->ncmds; ++i) {
        load_command cmd;
        if (left<sizeof cmd) return false;
        std::memcpy(&cmd,p,sizeof cmd);
        if (cmd.cmdsize<sizeof cmd || cmd.cmdsize>left) return false;
        if (cmd.cmd==LC_UUID) {
            constexpr unsigned char uuid[]={0xcf,0x5e,0x3b,0xc2,0xda,0x54,0x39,0xd5,
                                           0x80,0x1c,0x3f,0xd6,0xc0,0x6c,0x0f,0xcb};
            return cmd.cmdsize==sizeof(uuid_command) &&
                   !std::memcmp(p+offsetof(uuid_command,uuid),uuid,sizeof uuid);
        }
        left-=cmd.cmdsize;
        p+=cmd.cmdsize;
    }
    return false;
}

// dyld's first entry can be a library during loader initialization.
// Match the actual executable, the loader's slide and the full build UUID.
template<class Header, class Slide>
const mach_header* findGame(uint32_t count, uintptr_t expected, Header header, Slide slide) {
    for (uint32_t i=0; i<count; ++i) {
        const auto* candidate=header(i);
        if (supported(candidate) && uintptr_t(slide(i))==expected) return candidate;
    }
    return nullptr;
}
} // namespace prairie
