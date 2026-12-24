#!/usr/bin/env python3
"""Exercise the actual model-tag bridge using synthetic memory regions."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/foot_yaw_model_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'resolver.cpp').read_text(encoding='utf-8')
bridge = source[source.index('namespace {\n// Model groups'):source.index('\nbool Resolver::PrepareMovementFootYaw(')]
pre = r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <limits>
#include <utility>
#include <vector>
#include "foot_yaw.h"
#define __thiscall
#define XOR(x) x
constexpr unsigned MEM_COMMIT=1,PAGE_NOACCESS=2,PAGE_GUARD=4,PAGE_READONLY=8,PAGE_READWRITE=16,PAGE_WRITECOPY=32,PAGE_EXECUTE_READ=64,PAGE_EXECUTE_READWRITE=128,PAGE_EXECUTE_WRITECOPY=256;
struct MEMORY_BASIC_INFORMATION{void* BaseAddress{};std::size_t RegionSize{};unsigned State{},Protect{};};
struct CStudioHdr{void* m_pStudioHdr{};void* m_pVModel{};};
struct Player{CStudioHdr* hdr{};CStudioHdr* m_studioHdr(){return hdr;}};
std::vector<std::pair<std::uintptr_t,std::size_t>> regions;
std::size_t query(const void* p,MEMORY_BASIC_INFORMATION* info,std::size_t){
 const auto a=reinterpret_cast<std::uintptr_t>(p);for(auto r:regions)if(a>=r.first&&a-r.first<r.second){*info={reinterpret_cast<void*>(r.first),r.second,MEM_COMMIT,PAGE_READONLY};return sizeof(*info);}return 0;
}
struct Winapi{decltype(&query) VirtualQuery{query};}g_winapi;
void* descriptor{};void* find_sequence(CStudioHdr*,int sequence){assert(sequence==24);return descriptor;}
struct Address{template<class T>T as()const{return reinterpret_cast<T>(&find_sequence);}};
struct Csgo{int studioHdr{1},m_client_dll{};}g_csgo;
namespace pattern{Address find(int,const char*){return {};}}
template<class T>void put(std::vector<std::uint8_t>&v,std::size_t at,T val){assert(at+sizeof(T)<=v.size());std::memcpy(v.data()+at,&val,sizeof(T));}
'''
post = r'''
int main(){
 std::vector<std::uint8_t>model(2048),vmodel(64);CStudioHdr studio{model.data(),nullptr};Player p{&studio};
 regions={{reinterpret_cast<std::uintptr_t>(&studio),sizeof(studio)},{reinterpret_cast<std::uintptr_t>(model.data()),model.size()},{reinterpret_cast<std::uintptr_t>(vmodel.data()),vmodel.size()}};
 put(model,0,std::uint32_t(0x54534449));put(model,4,std::int32_t(49));put(model,0x4c,std::int32_t(model.size()));put(model,0xbc,std::int32_t(25));
 const std::size_t seq=256,tags_at=512;descriptor=model.data()+seq;put(model,seq,std::int32_t(-256));put(model,seq+0xc0,std::int32_t(256));put(model,seq+0xc4,std::int32_t(8));
 for(int i=0;i<8;++i){const auto at=tags_at+std::size_t(i)*12;put(model,at,std::int32_t(i+1));put(model,at+4,float(i)/10.f);put(model,at+8,std::int32_t(0));}
 foot_yaw::tags tags{};assert(movement_tags(&p,24,tags)&&tags.present==255&&tags.cycle[3]>.29f);
 assert(!movement_tags(&p,25,tags));assert(!movement_tags(&p,1,tags));
 studio.m_pVModel=vmodel.data();put(vmodel,0x14,std::int32_t(25));assert(movement_tags(&p,24,tags)&&tags.present==255);
 put(vmodel,0x14,std::int32_t(24));assert(!movement_tags(&p,24,tags));put(vmodel,0x14,std::int32_t(25));
 descriptor=reinterpret_cast<void*>(std::uintptr_t(1));assert(!movement_tags(&p,24,tags));descriptor=model.data()+seq;
 put(model,seq,std::int32_t(1));assert(!movement_tags(&p,24,tags));put(model,seq,std::int32_t(-256));
 regions.pop_back();assert(!movement_tags(&p,24,tags));studio.m_pVModel=nullptr;
 g_csgo.studioHdr=0;assert(!movement_tags(&p,24,tags));g_csgo.studioHdr=1;g_winapi.VirtualQuery=nullptr;assert(!movement_tags(&p,24,tags));
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-foot-yaw-model-') as tmp:
    src = Path(tmp) / 'bridge.cpp'
    src.write_text(pre + bridge + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        out = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(out)], check=True)
        subprocess.run([str(out)], check=True)
print('actual model-tag bridge, virtual models, and guarded fallbacks passed')
