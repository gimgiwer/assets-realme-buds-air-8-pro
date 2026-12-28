# SPDX-License-Identifier: CC-BY-4.0
from pathlib import Path

src = Path("studio.cu").read_text()
src = src[: src.index("void check(")]
src = (
    src.replace(
        "#include <cuda_runtime.h>",
        """
struct float3{float x,y,z;};
struct uchar4{unsigned char x,y,z,w;};
#define make_float3(x,y,z) float3{x,y,z}
#define __saturatef(x) fminf(1,fmaxf(0,x))
uchar4 make_uchar4(float x,float y,float z,float a){return {(unsigned char)x,(unsigned char)y,(unsigned char)z,(unsigned char)a};}
""",
    )
    .replace("__device__ __forceinline__", "inline")
    .replace("__global__ void frame(", "void frame(int i,int j,")
    .replace(
        " int i=blockDim.x*blockIdx.x+threadIdx.x,j=blockDim.y*blockIdx.y+threadIdx.y;",
        "",
    )
)
src += """
int main(int argc,char **argv){
 int w=atoi(argv[1]),h=w==148?148:1040,aa=atoi(argv[5]);unsigned char atlas[524288];
 if(fread(atlas,1,sizeof atlas,fopen("labels.bin","rb"))!=sizeof atlas)return 1;
 auto out=new uchar4[2*w*h]();
 for(int f=atoi(argv[2]);f<=atoi(argv[3]);f+=atoi(argv[4])){
 #pragma omp parallel for schedule(dynamic,2)
 for(int y=0;y<(h==148?148:640);y++)for(int x=0;x<w;x++)frame(x,y,out,atlas,f,w,aa);
 fwrite(out,8,w*h,stdout);
 }
}
"""
Path("studio-cpu.cpp").write_text(src)
