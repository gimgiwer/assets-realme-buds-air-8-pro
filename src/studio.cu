// SPDX-License-Identifier: CC-BY-4.0
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#define D __device__ __forceinline__
using V=float3;
D V v(float x,float y,float z){return make_float3(x,y,z);}
D V operator+(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
D V operator-(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
D V operator*(V a,float t){return v(a.x*t,a.y*t,a.z*t);}
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D float len(V a){return sqrtf(dot(a,a));}
D float sq(float x){return x*x;}
D float l(float x,float y){return sqrtf(x*x+y*y);}
D float sat(float x){return __saturatef(x);}
D void rot(float &x,float &y,float a){float u=x*cosf(a)-y*sinf(a);y=y*cosf(a)+x*sinf(a);x=u;}
D float edge(float x,float y){return fminf(0,fmaxf(x,y))+l(fmaxf(x,0),fmaxf(y,0));}
D float rr(float x,float z,float w,float h,float r){return edge(fabsf(x)-w+r,fabsf(z)-h+r)-r;}
D float shell(V p,float w,float h,float r,float b,float bevel){return edge(rr(p.x,p.z,w,h,r)+bevel,fabsf(p.y)-b+bevel)-bevel;}
D float ell(V p,V s){return (len(v(p.x/s.x,p.y/s.y,p.z/s.z))-1)*fminf(s.x,fminf(s.y,s.z));}
struct Hit{float d;int id;V p;
 D void add(float t,int m,V q){if(t<d){d=t;id=m;p=q;}}
};
constexpr float lidLimit=1.57079632679f;
struct Scene{float angle,tilt,open;int type;float lift,travel,close,led;};
D void bud(Hit &h,V p){
 // Local positive x points towards the stem.
 V q=p-v(.146f,-.255f,.177f);
 float a=l(q.x,fmaxf(0,fabsf(q.y)-.247f));
 h.add(edge(a-.052f,fabsf(q.z)-.042f)-.057f,2,q);
 h.add(edge(a-.087f,fabsf(q.z-.098f)-.001f)-.008f,3,q);
 V b=p-v(-.018f,.018f,.038f);rot(b.x,b.z,.42f);rot(b.x,b.y,-.35f);
 // The oval shell runs under the silicone skirt.
 V shellPoint=b;
 shellPoint.x+=.048f;
 h.add(fmaxf(ell(shellPoint,v(.299f,.228f,.229f)),-b.x-.298f),1,b);
 b.x+=.322f;rot(b.x,b.z,-.24f);b.z+=.012f;
 float r=l(b.y*1.08f,b.z);
 float shell=ell(b,v(.154f,.171f,.175f));
 // Blend the curved silicone surface into the bore without a flat end cap.
 float bore=fminf(-b.x-.021f,.068f-r);
 float lip=fmaxf(shell,bore)+.014f*sq(sat(1-fabsf(shell-bore)/.056f));
 h.add(fmaxf(lip,b.x-.105f),4,b);
 {
   // Project the upper contact to stem axis onto the grille plane.
   float height=.874f*b.y-.485f*b.z;
   float rail=fminf(fabsf(height),fabsf(fabsf(height)-.032f));
   h.add(edge(r-.082f,fabsf(b.x+.036f)-.018f),13,b);
   h.add(edge(r-.079f,l(rail,b.x+.055f)-.0065f),14,b);
 }
}
// The two halves meet on the straight belt; only the outer faces taper.
D float housing(V p,float height){
 float wall=rr(p.x,p.z,1,.80f,.475f);
 float slope=(wall+.945f*(p.y-.17f))*.727f;
 float outer=edge(wall+.025f,slope+.025f)-.025f;
 outer=edge(outer+.042f,p.y-height+.042f)-.042f;
 return edge(outer+.004f,.003f-p.y+.004f)-.004f;
}
// The front recess straddles the parting plane when the lid is closed.
D float thumbCut(V p){
 return edge(rr(p.x,p.y,.334f,.051f,.031f),.787f-p.z);
}
D float keyEdge(V p){
 return rr(p.x,p.z-.56f,.14f,.094f,.088f);
}
D float blendWell(float a,float b,float radius){
 return fminf(a,b)-.25f*radius*sq(sat(1-fabsf(a-b)/radius));
}
D Hit sdf(V p,Scene s){
 Hit h={10,0,p};
 if(s.type==1){
   // Both objects contribute to the distance even when their projections overlap.
   float shift=.146f*sq(sinf(s.angle));
   bud(h,v(.391f+p.x,p.y-.162f+shift,p.z));h.id+=20;
   bud(h,v(.391f-p.x,p.y-.162f-shift,p.z));
   return h;
 }
 float base=housing(v(p.x,-p.y,p.z),.401f);
 float usb=rr(p.x,p.y+.098f,.15f,.049f,.047f);

 {

   base=fmaxf(base,-edge(usb,p.z+.73f));
   h.add(edge(rr(p.x,p.y+.098f,.112f,.011f,.01f),fabsf(p.z+.765f)-.024f),9,p);
 }
 float tab=edge(rr(p.x,p.y-.043f,.384f,.09f,.009f),fabsf(p.z+.763f)-.0368f);
 base=fminf(base,tab);
 V inner=p-v(0,.026f,0);
 float deck=shell(inner,.954f,.741f,.416f,.116f,.016f);
 h.add(fmaxf(edge(fabsf(rr(p.x,p.z,.984f,.784f,.459f))-.01f,fabsf(p.y)-.004f),-thumbCut(p)),10,p);
 V q=v(fabsf(p.x)-.309f,p.y+.067f,p.z+.225f);
 rot(q.x,q.z, .41f);q.x=-q.x;rot(q.y,q.z,1.5707963f);
 float bowl=rr(fabsf(p.x)-.450f,p.z+.258f,.482f,.303f,.288f);
 float channel=rr(q.x-.150f,q.y+.322f,.145f,.454f,.143f);
 float cup=edge(bowl+.24f,-p.y+.085f)-.24f;
 float cushion=ell(v(fabsf(p.x)-.674f,p.y-.061f,p.z+.263f),v(.259f,.272f,.277f));
 cup=blendWell(cup,cushion,.070f);
 float socket=ell(v(fabsf(p.x)-.340f,p.y-.050f,p.z+.253f),v(.34f,.379f,.326f));
 cup=blendWell(cup,socket,.115f);
 float groove=edge(channel+.128f,-p.y+.041f)-.128f;
 float well=blendWell(cup,groove,.084f);
 Hit seated={10,0,q};
 rot(q.y,q.z,-.17f);q=q*(1/1.20f);rot(q.x,q.z,-.165f);
 bud(seated,q);
 well=blendWell(well,seated.d*1.20f-.022f,.050f);
 float key=keyEdge(p);
 float slot=edge(key+.002f,.129f-p.y)-.006f;
 float tray=fmaxf(fmaxf(fmaxf(fminf(base,deck),-well),-slot),-thumbCut(p));
 h.add(tray,(-well>fminf(base,deck)&&-well>-slot)?12:5,p);
 float pin=l(fabsf(p.x)-.335f,fabsf(p.z+.326f)-.147f);
 float top=p.z<-.345f?-.218f:-.301f;
 h.add(edge(pin-.002f,fabsf(p.y-top+.036f)-.018f)-.018f,11,p);
 // The matte key and deck share the same top plane.
 h.add(edge(key+.007f,fabsf(p.y-.130f)-.008f)-.004f,6,p);
 if(s.type!=3){h.add(seated.d*1.20f,seated.id,seated.p);if(p.x<0&&h.id<=4)h.id+=20;}
 else {
   // Carry the seated pose into camera space as the case slides away.
   float a=s.lift, m=s.travel;
   V camera=p-v(0,.52f,-.32f)*(s.open/lidLimit);

   rot(camera.y,camera.z,s.tilt);
   for(int side=-1;side<=1;side+=2){
     if(a==0){
       if(p.x*side>=0){h.add(seated.d*1.20f,seated.id,seated.p);if(side<0&&h.id<=4)h.id+=20;}
       continue;
     }
     V local=camera;
     float arc=4*m*(1-m);
     float size=1+.187845f*m;
     local.x=side*(local.x+420.f/181*m)-(.309f*(1-m)+.391f*size*m);
     local.y-=(-.587f*cosf(.60f)-.095f*sinf(.60f))*(1-a)+
       a*(.67f*(1-m)+.162f*size*cosf(.18f)*m)+side*.13f*arc;
     local.z-=(-.587f*sinf(.60f)+.095f*cosf(.60f))*(1-a)+a*(1.04f+side*.37f*arc);
     // Clear the channel before turning the stem.
     float retract=.32f*a*sq(sq(1-a));
     local.y-=retract*sinf(.60f);
     local.z+=retract*cosf(.60f);
     float turn=a*a*(2-a);
     local=local*(1/size);
     rot(local.y,local.z,-(.60f*(1-turn)+.18f*turn));
     rot(local.x,local.z, .41f*(1-turn)+side*.19f*arc);
     local.x=-local.x;
     rot(local.y,local.z,1.5707963f*(1-turn));
     rot(local.y,local.z,-.17f*(1-turn));local=local*(1/(1+.20f*(1-turn)));rot(local.x,local.z,-.165f*(1-turn));
     Hit obj={10,0,local};
     bud(obj,local);
     h.add(obj.d*size,obj.id+(side<0?20:0),obj.p);
   }
 }
 V t=p-v(0,0,-.715f);
 rot(t.y,t.z,s.open);t.z-=.715f;
 float lid=housing(t,.389f);
 lid=fmaxf(lid,-thumbCut(t));
 lid=fmaxf(lid,-edge(rr(t.x,t.y,.39f,.136f,.009f),t.z+.712f));
 float recess=shell(t,.924f,.724f,.400f,.346f,.246f);
 recess=-blendWell(-recess,-(rr(t.x,t.z,1,.80f,.475f)+.945f*(t.y-.17f)+.042f)*.727f,.05f);
 recess=fmaxf(recess,-t.z-.692f);
 recess=blendWell(recess,shell(t,.966f,.752f,.423f,.151f,.016f),.055f);
 h.add(fmaxf(lid,-recess),7,t);
 h.add(shell(t-v(0,.389f,0),.758f,.559f,.266f,.012f,.008f),8,t);
 return h;
}
D float decal(unsigned char* a,int i,float x,float y,float w,float h){
 x=x/w+.5f;y=.5f-y/h;
 return x>=0&&x<1&&y>=0&&y<1?a[(int(y*100)+100*i)*1024+int(x*1024)]/255.f:0;
}
D float glow(float x,float w){return expf(-sq(x/w));}
// Transform the fixed studio light into the same space as the camera rays.
D float visibility(V p,V n,Scene s){
 V light=v(-.54f,.79f,.29f);
 rot(light.y,light.z,-s.tilt);rot(light.x,light.z,s.angle);
 if(s.type==2)rot(light.y,light.z,-1.19f);
 if(dot(n,light)<=0)return 0;
 V start=p+n*.0025f;
 float vis=1,t=.008f;
 for(int i=0;i<36&&t<2.8f;i++){
   float d=sdf(start+light*t,s).d;
   if(d<.0004f)return 0;
   vis=fminf(vis,5.f*d/t);
   t+=fmaxf(.003f,.88f*d);
 }
 return vis*vis*(3-2*vis);
}
D V shade(V p,V ray,Scene s,Hit hit,unsigned char* atlas,V &white){
 float e=.0007f;
 V x=v(e,0,0),y=v(0,e,0),z=v(0,0,e);
 V n=v(sdf(p+x,s).d-sdf(p-x,s).d,sdf(p+y,s).d-sdf(p-y,s).d,sdf(p+z,s).d-sdf(p-z,s).d);
 n=n*(1/fmaxf(1e-8f,len(n)));
 float ao=.4f+.35f*sat(sdf(p+n*.06f,s).d/.06f)+.25f*sat(sdf(p+n*.21f,s).d/.21f);
 float lit=visibility(p,n,s);
 if(s.type==2||s.type==3)ray=ray*(1.f/len(ray));
 float facing=sat(-dot(ray,n));
 V r=ray+n*(2*facing);
 if(s.type==2){rot(r.y,r.z,1.19f);rot(n.y,n.z,1.19f);}
 rot(r.x,r.z,-s.angle);rot(r.y,r.z,s.tilt);
 rot(n.x,n.z,-s.angle);rot(n.y,n.z,s.tilt);
 V studio=p;
 if(s.type==2)rot(studio.y,studio.z,1.19f);
 rot(studio.x,studio.z,-s.angle);rot(studio.y,studio.z,s.tilt);
 if(s.type==3&&hit.id%20<=4)studio.x=(studio.x+420.f/181*s.travel)/(1+.187845f*s.travel);
 int m=hit.id%20;V q=hit.p;
 float rough=m==4?.54f:m==5||m==6||m==7?.27f:m==3||m==8?.055f:.14f;
 float diffuse=sat(dot(n,v(-.54f,.79f,.29f)));
 float c=12+rough*23+(m==4?44:23)*diffuse;
 float key=r.x+.56f+.21f*r.y+.15f*studio.x;
 float spec=glow(key,.17f+rough)*sat(1.3f+r.y)*sat(1+r.z)*95+
   glow(r.x-.78f,.062f+rough)*sat(1.1f+r.y)*82+
   glow(r.y-.83f,.09f+rough)*sat(.65f-r.x)*112+
   glow(r.x+.87f,.035f+rough)*sat(.7f-r.y)*65;
 c+=spec*(1-1.42f*rough)+powf(1-facing,3.f)*(176-120*rough);
 float w=211+55*diffuse+spec*.32f-42*sq(1-facing);
 if(m==1||m==2){
   c=6+23*diffuse+spec*.78f+glow(r.x+.7f,.06f)*46+powf(1-facing,3.f)*118;
 }
 if(m==1){
   // A broad softbox keeps the curved shell readable around the L/R marks.
   float keyLight=sat(dot(n,v(-.47f,.68f,.56f)));
   float softbox=powf(keyLight,13.f);
   float rimLight=powf(sat(dot(n,v(.85f,.48f,.21f))),12.f);
   c=12+37*diffuse+92*softbox+75*powf(keyLight,95.f)+48*rimLight+48*powf(1-facing,3.f);
   w=210+50*diffuse+19*softbox+10*rimLight-25*sq(1-facing);
   // Locate the joint in stem space, before the head rotations.
   V seam=q;
   rot(seam.x,seam.y,.35f);
   rot(seam.x,seam.z,-.42f);
   seam=seam+v(-.018f,.018f,.038f);
   if(fabsf(seam.z+.14f*seam.x+.035f*seam.y-.057f)<.0017f){c*=.73f;w*=.88f;}
   if(q.z<0){
     float u=(q.x-.034f)*(hit.id>20?-1:1),v0=q.y-.046f;
     if(rr(u,v0,.046f,.075f,.043f)<0){
       c=116+19*diffuse-106*decal(atlas,hit.id>20?3:4,u,v0+.014f,.044f,.058f);
       w=106+c;
       if(rr(u,v0-.039f,.022f,.006f,.005f)<0)c=w=18;
     }
     float contact=l(q.x-.034f,fabsf(q.y-.046f)-.119f);
     if(contact<.021f){white=v(189,153,95)*(ao*(contact>.018f?.42f:.72f+.42f*diffuse));return white;}
     if(rr(q.x-.14f,q.y-.029f,.014f,.031f,.013f)<0)c=w=5;
   }
 }
 if(m==2&&q.y<-.50f&&rr(q.x,q.z,.042f,.012f,.011f)<0)c=w=5;
 if(m==3){
   float d=l(q.x,q.y-.247f);
   float seatedWeight=s.type==1?0.f:s.type==3?1-s.lift:1.f;
   c=15+(149-67*seatedWeight)*glow(q.x+.046f+.036f*r.x+.018f*r.y,.064f)+spec*.21f+38*sq(1-facing);
   float face=46+214*glow(q.x+.036f+.013f*r.x,.085f)+spec*.18f;
   float bevel=sat((.107f-q.z)/.005f);
   float trim=149+32*diffuse+spec*.24f;
   float blend=fmaxf(bevel,sat((.94f-facing)*1.32f));
   w=face+(trim-face)*blend;
   if(q.z<.104f)c*=.55f;

   if(d<.015f){c=75+12*diffuse;w=247;}
 }
 if(m==4){
   w=209+60*diffuse+spec*.11f-23*sq(1-facing);
   c=24+37*diffuse+spec*.13f+39*sq(1-facing);
 }
 if(m==13){
   float weave=sq(sinf(q.y*425)*sinf(q.z*425));
   c=w=10+16*weave;
 }
 if(m==14){c=65+55*diffuse;w=183+48*diffuse;}
 if(m==5||m==6||m==7){
   float soft=glow(r.x+.66f+.18f*r.y,.37f)*sat(1+r.y);
   c=12+15*diffuse+12*soft+spec*.095f+44*powf(1-facing,4.f);
   float wall=rr(q.x,q.z,1,.8f,.475f);
   float band=glow(fabsf(q.y)-.17f,.024f);
   if(wall>-.26f && (m==7||(m==5&&q.y<.125f))){
     float strip=glow(n.x+.57f,.24f)*(.5f+.5f*sat(n.y));
     c+=strip*(15+14*band)+4*band;
     c+=sat((.18f-fabsf(q.y))*50)*6*(1-.46f*q.x)*sat(1-n.y);
     if(m==7)c+=sat((q.y-.17f)*26)*7;
   }
   w=198+60*diffuse+15*soft+spec*.14f-19*sq(1-facing);
   if(m==5&&q.z<-.71f&&rr(q.x,q.y+.098f,.15f,.049f,.047f)<.001f)c=w=4;
 }
 if(m==11){
   float shine=glow(r.x+.37f,.28f)*glow(r.y-.6f,.37f);
   white=v(200,139,52)*(.48f+.60f*diffuse)+v(108,124,165)*shine;return white;
 }
 if(m==12){
   float box=glow(r.x+.50f,.105f)*glow(r.y-.55f,.34f);
   float rim=glow(r.y-.75f+.13f*r.x,.052f);
   float light=glow(r.x-.31f,.066f)*glow(r.y-.51f,.12f);
   float edgeLight=glow(r.x+.75f,.050f)*sat(1+r.y);
   c=18+18*diffuse+.42f*spec+138*box+23*rim+52*sq(1-facing)+202*light+31*edgeLight;
   w=204+52*diffuse+.26f*spec+22*rim;
 }
 if(m==9)c=w=37;
 if(m==10){c=16;w=212;}
 if(m==5){

   if(q.y>.032f&&q.z>-.72f)c+=20+7*sat(.5f-q.x);

 }
 if(m==6)c+=20+7*sat(.5f-q.x);
 float inner=0;
 if(m==7){
   // The entire cavity has the same diffuse plastic, including the shoulders.
   inner=sat(housing(q,.389f)*-35.f);
   ao+=inner*.45f*(1-ao);
   c+=(23+10*diffuse+3*facing-c)*inner;
   w+=(213+30*diffuse+4*facing-w)*inner;
 }
 if(m==7&&q.y>.33f&&q.y<.35f){
    w-=40*decal(atlas,1,q.x,q.z,.49f,.068f)+63*decal(atlas,2,q.x-.110f,q.z+.179f,.75f,.218f);
    c+=-15*decal(atlas,1,q.x,q.z,.49f,.068f)+54*decal(atlas,2,q.x-.110f,q.z+.179f,.75f,.218f);
 }
 if(m==8){
   float k=-studio.x+.7f*studio.y+.15f+.68f*r.x-.50f*r.y;
   c=8+46*glow(k-.72f,.67f)+15*sat(k*220)+.17f*spec+54*sq(1-facing);
   w=126+73*glow(k-.58f,.78f)+26*sat(k*100)+spec*.06f;
   w+=(248-w)*decal(atlas,0,q.x-.32f,-q.z,.64f,.134f);
   c+=(92-c)*decal(atlas,0,q.x-.32f,-q.z,.64f,.134f);
 }
 if(m<=4){
   c=fmaxf(0,1.14f*c-2);
   if(c>190)c=190+18*(1-expf((190-c)/18));
 }
 float shadow=(1-lit)*sat(diffuse*4)*(1-.55f*inner);
 c*=1-.38f*shadow;
 w*=1-.30f*shadow;
 w*=.26f+.74f*ao;
 if(w>245)w=245+10*(1-expf((245-w)*.1f));
 white=v(w,w,w);
 c=fmaxf(0,c)*(m==12?.55f+.45f*ao:ao);
 V col=v(c*.982f,c*.99f,c);
 // Blend into each finish so the unlit edge stays the colour of the case.
 if(m==5&&q.z>.76f){
   float led=sat((.015f-l(q.x+.29f,q.y+.0255f))/.004f)*(s.type==3?s.led:1.f);
   V green=v(50,250,101);
   white=white*(1-led)+green*led;
   col=col*(1-led)+green*led;
 }
 return col;
}
D float ease(float f){f=sat(f);return f*f*(3-2*f);}
__global__ void frame(uchar4* out,unsigned char* atlas,int f,int w,int aa){
 int i=blockDim.x*blockIdx.x+threadIdx.x,j=blockDim.y*blockIdx.y+threadIdx.y;
 bool cap=w==148;
 if(i>=w||j>=(cap?148:1040))return;
 bool macro=w==1200;
 bool intro=!cap&&f>=780&&f<954;
 bool duo=f>=954||cap, buds=cap||(duo&&i<465);
 float spin=6.2831853f;
 Scene s={0,0,0,buds?1:duo?2:0};
 float cx=480,cy=303,scale=187;
 if(intro){
   float t=f-780, enter=ease(t/36), open=ease((t-36)/39);
   float lift=ease((t-78)/48), move=ease((t-120)/54), close=ease((t-130)/44);
   s.type=3;s.lift=lift;s.travel=move;s.close=close;s.led=ease((t-29)/9);
   s.open=lidLimit*open*(1-close);
   s.tilt=1.14f-.54f*open+.77f*close;
   scale=181-38*(1-enter);
   cx=480+197*move;
   cy=309+424*(1-enter)-42*move;
 }else if(duo){
   s.angle=spin*(cap?f/180.f:(f-954)/474.f);
   cx=cap?74:buds?257:677;cy=cap?74:267;
   scale=cap?79:buds?215:181;
   s.tilt=.18f;
   // Orthographic inspection views outside the video timeline.
   if(f==1500||f==1501){
     s.tilt=-1.19f; s.angle=0;
   }
 }else{
   float enter=ease(f/53.f),open=ease((f-31)/67.f),pair=ease((f-576)/63.f);
   s.angle=-.81f*(1-enter)+spin*sat((f-121)/438.f)+.18f*sinf(pair*3.141593f);
   s.tilt=1.04f-.53f*open+.49f*pair-.18f*sq(sinf(s.angle*.5f))*open;
   cy+=180*(1-enter)+281*(1-ease(f/38.f))+6*open;
   scale-=53*(1-enter)+9*open;
   s.open=lidLimit*open;
 }
 if(macro){cx=600;cy=313;scale=573;s.type=1;s.tilt=.105f;s.angle=spin*(f-954)/474.f;}
 if(!cap&&!macro&&(j>=640||(!intro&&fabsf(i-cx)>(buds?205:340))||fabsf(j-cy)>352)){out[2*(j*w+i)]=out[2*(j*w+i)+1]={0,0,0,0};return;}
 V sum=v(0,0,0),light=sum;int count=0;
 for(int u=0;u<aa;u++)for(int k=0;k<aa;k++){
   V p=v((i+(u+.5f)/aa-cx)/scale,(cy-j-(k+.5f)/aa)/scale,2.65f);
   V ray=v(0,0,-1);
   rot(p.y,p.z,-s.tilt);rot(ray.y,ray.z,-s.tilt);
   rot(p.x,p.z,s.angle);rot(ray.x,ray.z,s.angle);
   if(duo&&!buds&&!macro){rot(p.y,p.z,-1.19f);rot(ray.y,ray.z,-1.19f);}

   if(f==1501){p.z=-p.z;ray.z=-ray.z;}
   if(!duo)p=p+v(0,.52f,-.32f)*(s.open/lidLimit);
   float t=0;
   for(int a=0;a<112&&t<5.2f;a++){
     V pos=p+ray*t;
     Hit h=sdf(pos,s);
     if(h.d<.00036f){V bright;sum=sum+shade(pos,ray,s,h,atlas,bright);light=light+bright;count++;break;}
     t+=h.d*.88f;
   }
 }
 if(count){sum=sum*(1.f/count);light=light*(1.f/count);}
 out[2*(j*w+i)]=make_uchar4(fminf(255,sum.x),fminf(255,sum.y),fminf(255,sum.z),roundf(255.f*count/(aa*aa)*(cap||macro?1.f:ease((640-j)/54.f))));
 out[2*(j*w+i)+1]=make_uchar4(fminf(255,light.x),fminf(255,light.y),fminf(255,light.z),out[2*(j*w+i)].w);
}
void check(cudaError_t e){if(e){fprintf(stderr,"%s\n",cudaGetErrorString(e));exit(2);}}
int main(int argc,char**argv){
 int w=atoi(argv[1]),size=w*(w==148?148:1040)*8;
 unsigned char a[524288],*atlas,*host=(unsigned char*)malloc(size);
 FILE *file=fopen("labels.bin","rb");if(!file||fread(a,1,sizeof a,file)!=sizeof a)return 1;
 uchar4 *out;check(cudaMalloc(&out,size));check(cudaMalloc(&atlas,sizeof a));
 check(cudaMemcpy(atlas,a,sizeof a,cudaMemcpyHostToDevice));
 for(int f=atoi(argv[2]);f<=atoi(argv[3]);f+=atoi(argv[4])){
 frame<<<dim3((w+15)/16,w==148?10:65),dim3(16,16)>>>(out,atlas,f,w,atoi(argv[5]));
 check(cudaMemcpy(host,out,size,cudaMemcpyDeviceToHost));
 if(fwrite(host,1,size,stdout)!=size)return 3;
 }
}
