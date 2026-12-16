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
            constexpr unsigned char uuid[]={0xd2,0xc6,0x61,0x19,0x98,0x35,0x38,0x51,
                                           0x8e,0xde,0x4b,0xca,0x93,0x54,0xc1,0xc6};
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
