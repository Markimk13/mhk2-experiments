/* Loads the original exe's image at its own address and calls the contact code (box against triangles).
   Never runs the game: only the pure functions 4EFD90, 4EF7C0, 4EFA70. */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <float.h>
typedef unsigned char u8; typedef unsigned int u32;
static u8 room[0x1400000];
static int load(const char*p){
  FILE*f=fopen(p,"rb"); long n; u8*d; IMAGE_NT_HEADERS32*nt; IMAGE_SECTION_HEADER*s; int i;
  if(!f) return 1; fseek(f,0,2); n=ftell(f); rewind(f); d=malloc(n); fread(d,1,n,f); fclose(f);
  nt=(void*)(d+((IMAGE_DOS_HEADER*)d)->e_lfanew);
  {DWORD o; if((u32)room>0x400000||(u32)room+sizeof room<0x400000+nt->OptionalHeader.SizeOfImage) {fprintf(stderr,"room %p size %x\n",room,nt->OptionalHeader.SizeOfImage);return 2;} if(!VirtualProtect((void*)0x400000,nt->OptionalHeader.SizeOfImage,PAGE_EXECUTE_READWRITE,&o)) return 3;}
  s=IMAGE_FIRST_SECTION(nt);
  for(i=0;i<nt->FileHeader.NumberOfSections;i++) memcpy((u8*)0x400000+s[i].VirtualAddress,d+s[i].PointerToRawData,
     min(s[i].SizeOfRawData, s[i].Misc.VirtualSize?s[i].Misc.VirtualSize:s[i].SizeOfRawData));
  return 0;}
static __declspec(align(16)) u8 ctx[0x100],box[0x60],tri[256][0x60],pbuf[300][0x120],vbuf[4000][16],out[300][0xE0],body[2][0x300];
static __declspec(align(16)) float mb[16],mi[16]; static u32 world[0x100],w70[4];
#define F(p,o) (*(float*)((u8*)(p)+(o)))
#define U(p,o) (*(u32*)((u8*)(p)+(o)))
#define W(p,o) (*(unsigned short*)((u8*)(p)+(o)))
typedef int (__cdecl*f4)(void*,void*,void*,float); typedef int(__cdecl*f5)(void*,void*,int,void*,int); typedef int(__cdecl*f3)(void*,float,void*);
typedef void(__cdecl*fi)(void*,void*);
static void rd(void*p,int n){ if(fread(p,1,n,stdin)!=(size_t)n) exit(0);}
int main(int c,char**v){ int r=load(v[1]),k; if(r){fprintf(stderr,"load %d\n",r);return r;}
  _setmode(0,0x8000); _setmode(1,0x8000); setvbuf(stdout,0,_IOFBF,1<<20);
  if(c>2) _controlfp(_PC_24,_MCW_PC);
  for(k=3;k+1<c;k+=2){ /* patches: address hexbytes */ u32 a=strtoul(v[k],0,16); char*h=v[k+1]; for(;h[0]&&h[1];h+=2,a++){char t[3]={h[0],h[1],0}; *(u8*)a=(u8)strtoul(t,0,16);} }
  for(k=0;k<16;k+=5) mi[k]=1; mi[3]=0; U(mi,12)=0x20003;
  for(;;){ float tol,half[3]; int n,i,np=0,nc,j; struct{void*body;u32 part;void*shape;u32 mat;void*m;} pa,pb; void*pair[2];
    rd(&tol,4); rd(half,12); rd(mb,64); rd(&n,4);
    memset(ctx,0,sizeof ctx); memset(box,0,sizeof box); memset(pbuf,0,sizeof pbuf); memset(out,0,sizeof out);
    ((fi)0x4D4500)(box,half);
    U(ctx,0x2C)=(u32)pbuf; U(ctx,0x34)=300; U(ctx,0x38)=(u32)vbuf; U(ctx,0x40)=4000; F(ctx,0x70)=tol; F(ctx,0x74)=0.05f; 
    if(1){ float eps; rd(&eps,4); F(ctx,0x74)=eps; }
    U(world,0x70)=(u32)w70; 
    pa.body=body[0];pa.part=4;pa.shape=box;pa.mat=0;pa.m=mb; pb.body=body[1];pb.part=0;pb.mat=0;pb.m=mi; pair[0]=&pa;pair[1]=&pb;
    for(i=0;i<n;i++){ float t[12]; int bits,o0=U(ctx,0x30),ok,q; u8*P; float res[40]; rd(t,48); rd(&bits,4);
      memset(tri[i],0,0x60); for(j=0;j<3;j++) memcpy(tri[i]+16*j,t+3*j,12); memcpy(tri[i]+0x30,t+9,12);
      F(tri[i],0x1C)=t[0]*t[9]+t[1]*t[10]+t[2]*t[11]; U(tri[i],0x48)=bits; U(tri[i],0x44)=i; F(tri[i],0x50)=F(tri[i],0x54)=.2f; U(tri[i],0x5C)=0x5A1D78;
      pb.shape=tri[i]; pb.mat=i;
      ok=((f4)0x4EFD90)(ctx,world,pair,tol); memset(res,0,sizeof res); U(res,0)=ok;
      if(ok){ P=pbuf[o0]; memcpy(res+1,P+0x100,12); res[4]=F(P,0x110); U(res,20)=W(P,0x54); U(res,24)=W(P,0xD4); U(res,28)=U(P,0x7C); U(res,32)=U(P,0xFC); U(res,36)=W(P,0xD6);
        {static u8 sv[0x120]; memcpy(sv,P,0x120); memset(out[299],0,0xE0); q=((f3)0x4EF7C0)(P,tol,out[299]); memcpy(P,sv,0x120);} U(res,40)=q; if(q){ U(res,44)=U(out[299],0xAC); memcpy(res+12,out[299],12); 
          for(j=0;j<4;j++) memcpy(res+15+4*j,out[299]+12+40*j,16); } }
      fwrite(res,4,40,stdout); }
    np=U(ctx,0x30); memset(out,0,sizeof out); nc=np?((f5)0x4EFA70)(ctx,pbuf,np,out,290):0;
    fwrite(&nc,4,1,stdout); fwrite(out,0xE0,nc,stdout); fflush(stdout); }
}
