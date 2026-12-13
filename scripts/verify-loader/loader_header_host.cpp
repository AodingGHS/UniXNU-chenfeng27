// Host shim for the original DarwinBoot parser. The input is only read as data.
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>
using UINT64=uint64_t; using UINT32=uint32_t; using UINT8=uint8_t; using UINTN=size_t;
using BOOLEAN=bool; using EFI_STATUS=int;
#define STATIC static
#define VOID void
#define CONST const
#define TRUE true
#define FALSE false
#define MAX_UINT64 UINT64_MAX
#define SIZE_2MB (2ULL<<20)
#define SIZE_256MB (256ULL<<20)
#define SIZE_16KB 16384ULL
#define EFI_PAGE_SIZE 4096ULL
#define EFI_PAGE_MASK 4095ULL
#define EFI_SUCCESS 0
#define EFI_LOAD_ERROR __LINE__
#define EFI_UNSUPPORTED __LINE__
#define EFI_ERROR(s) ((s)!=0)
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
#define ALIGN_VALUE(a,b) (((a)+(b)-1)&~((b)-1))
#define ZeroMem(p,n) memset(p,0,n)
#define CompareMem memcmp
static UINT32 ReadUnaligned32(const UINT32 *p){UINT32 n; memcpy(&n,p,4);return n;}
static UINT64 ReadUnaligned64(const UINT64 *p){UINT64 n; memcpy(&n,p,8);return n;}
#include "Extracted.inc"

int main(int argc,char **argv) {
  if(argc!=4 && argc!=5) return 2;
  std::ifstream f(argv[1],std::ios::binary|std::ios::ate);
  if(!f || f.tellg()<32 || f.tellg()>static_cast<std::streamoff>(KERNEL_LIMIT)) return 3;
  std::vector<UINT8> data(f.tellg());
  f.seekg(0);
  if(!f.read(reinterpret_cast<char*>(data.data()),data.size())) return 4;
  KERNEL k{};
  if(argc==5) {
    std::cout<<ParseKernelHeader(data.data(),data.size(),std::stoull(argv[4]),&k)<<"\n";
    return 0;
  }
  if(!EFI_ERROR(ParseKernel(data.data(),31,&k))) return 5;
  auto root=ParseKernelHeader(data.data(),data.size(),0,&k);
  if(EFI_ERROR(root)){std::cout<<"rejected "<<root<<" root\n";return 0;}
  KERNEL header=k;
  auto status=ParseKernel(data.data(),data.size(),&k);
  if(EFI_ERROR(status)){std::cout<<"rejected "<<status<<" fileset "
    <<header.Base<<" "<<header.End<<" "<<header.Entry<<"\n";return 0;}
  UINT64 base=ALIGN_VALUE(std::stoull(argv[2]),BLOCK_SIZE)+(k.Base&(BLOCK_SIZE-1));
  LAYOUT l{};
  PlaceImage(base,&k,std::stoull(argv[3]),0,0,0,0,&l);
  std::cout<<k.Base<<" "<<k.End<<" "<<k.Entry<<" "<<k.Count<<" "<<base<<" "
           <<l.Args<<" "<<l.Tree<<" "<<l.Used<<"\n";
}
