#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef float f; typedef struct{f x,y,z;} v3;
static inline v3 V(f a,f b,f c){v3 r={a,b,c};return r;}
static inline v3 add(v3 a,v3 b){return V(a.x+b.x,a.y+b.y,a.z+b.z);} static inline v3 sub(v3 a,v3 b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline v3 mul(v3 a,f s){return V(a.x*s,a.y*s,a.z*s);} static inline f dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline v3 nrm(v3 a){f l=sqrtf(dot(a,a))+1e-12f;return mul(a,1/l);} static inline v3 crs(v3 a,v3 b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline f cl(f x,f a,f b){return x<a?a:x>b?b:x;} static inline f ss(f a,f b,f x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
#define MM 260
#define MI 40
typedef struct{int nv,nt;f*v,*n,*p,*a;int*t;f*uv;f dens;f *face;int head,headtex;}Mesh;
typedef struct{int w,h,lv;uint8_t*c[8],*n;}Tex; static Tex TX[128];
static void mip_kur(Tex*t,int w,int h,uint8_t*c);
/* normal dokusu da kademeli kucultulur: uzakta titreme/parlama olmaz. TX[64+i] = i'nin normali */
void set_doku(int i,int w,int h,uint8_t*c,uint8_t*n,int nw,int nh){Tex*t=&TX[i];t->n=n;mip_kur(t,w,h,c);if(i<60&&n){uint8_t*q=malloc((size_t)nw*nh*4);for(size_t k=0;k<(size_t)nw*nh;k++){q[k*4]=n[k*3];q[k*4+1]=n[k*3+1];q[k*4+2]=n[k*3+2];q[k*4+3]=255;}mip_kur(&TX[64+i],nw,nh,q);}}
static void mip_kur(Tex*t,int w,int h,uint8_t*c){t->w=w;t->h=h;t->c[0]=c;t->lv=1;for(int l=1;l<7;l++){int W=w>>l,H=h>>l;if(W<8||H<8)break;uint8_t*d=malloc(W*H*4),*s=t->c[l-1];int sw=w>>(l-1);for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int k=0;k<4;k++)d[(y*W+x)*4+k]=(s[(2*y*sw+2*x)*4+k]+s[(2*y*sw+2*x+1)*4+k]+s[((2*y+1)*sw+2*x)*4+k]+s[((2*y+1)*sw+2*x+1)*4+k]+2)/4;t->c[l]=d;t->lv++;}}
void derile(int nv,f*v,f*n,uint8_t*bi,f*bw,f*M,f*ov,f*on){for(int i=0;i<nv;i++){f A[12]={0};for(int k=0;k<4;k++){f w=bw[i*4+k];if(w<=0)continue;f*m=M+bi[i*4+k]*12;for(int j=0;j<12;j++)A[j]+=w*m[j];}f x=v[i*3],y=v[i*3+1],z=v[i*3+2],a=n[i*3],b=n[i*3+1],c=n[i*3+2];for(int r=0;r<3;r++){ov[i*3+r]=A[r*4]*x+A[r*4+1]*y+A[r*4+2]*z+A[r*4+3];on[i*3+r]=A[r*4]*a+A[r*4+1]*b+A[r*4+2]*c;}}}
 static Mesh ME[MM];
typedef struct{int mesh,num; f M[9],pos[3],scale,pal[9][3]; f glow[3]; f mat; f numy; f halka; int doku; int kes;}Inst;
static f *noise;static int NS=1024; static f*pano;static int PW,PH; static uint8_t*nums; static int NW,NH; static uint8_t*bord;static int BW,BH;
void set_mesh(int i,int nv,int nt,f*v,f*n,f*p,f*a,int*t){Mesh m={nv,nt,v,n,p,a,t,0,0};ME[i]=m;}
/* Optional second material on the skinned head, in rest-pose UVs.
   set_mesh resets bindings when a worker reuses its mesh slot. */
void set_face(int i,f *uvmask,int head,int tex){
 ME[i].face=uvmask;ME[i].head=head;ME[i].headtex=tex;
}
void set_uv(int i,f*uv,f dens){ME[i].uv=uv;ME[i].dens=dens;}
static void tsam(Tex*t,f u,f v,f lod,f*o){int l=(int)cl(lod,0,t->lv-1);int w=t->w>>l,h=t->h>>l;f X=cl(u*w-.5f,0,w-1.001f),Y=cl(v*h-.5f,0,h-1.001f);int i=X,j=Y;f a=X-i,b=Y-j;uint8_t*q=t->c[l]+(j*w+i)*4;int rw=w*4;for(int k=0;k<4;k++)o[k]=((q[k]*(1-a)+q[4+k]*a)*(1-b)+(q[rw+k]*(1-a)+q[rw+4+k]*a)*b)/255.f;}
/* The opacity tile encodes covered hair as 140, empty as 0. Filter the same
   mask in the light and camera passes. Only sample alpha, never the colour
   tile's material IDs. */
static inline int hair_covered(const Inst *inst,const Mesh *m,int tri,f b1,f b2){
 const Tex *tx=&TX[inst->doku-1];
 const int *t=m->t+tri*3;
 const f *a=m->uv+2*t[0],*b=m->uv+2*t[1],*c=m->uv+2*t[2];
 f u=a[0]+b1*(b[0]-a[0])+b2*(c[0]-a[0]);
 f v=a[1]+b1*(b[1]-a[1])+b2*(c[1]-a[1]);
 f x=cl(u*tx->w-.5f,tx->w-tx->h,tx->w-1.001f),y=cl(v*tx->h-.5f,0,tx->h-1.001f);
 int ix=(int)x,iy=(int)y,row=4*tx->w;
 const uint8_t *s=tx->c[0]+iy*row+ix*4+3;
 x-=ix;y-=iy;
 return ((1-x)*s[0]+x*s[4])*(1-y)+((1-x)*s[row]+x*s[row+4])*y>=70.f;
}
void set_tex(f*n,f*pa,int pw,int ph,uint8_t*nu,int nw,int nh,uint8_t*b,int bw,int bh){noise=n;pano=pa;PW=pw;PH=ph;nums=nu;NW=nw;NH=nh;bord=b;BW=bw;BH=bh;}
#define SM 2048
static f *smap[2]; typedef struct{v3 r,u,d;v3 c;f ext;}Lt; static Lt L[2];
typedef struct{f z,u,v;int tri;short inst;}G;
static v3 xf(Inst*I,f*p){v3 r;f s=I->scale;f x=p[0]*s,y=p[1]*s,z=p[2]*s;r.x=I->M[0]*x+I->M[1]*y+I->M[2]*z+I->pos[0];r.y=I->M[3]*x+I->M[4]*y+I->M[5]*z+I->pos[1];r.z=I->M[6]*x+I->M[7]*y+I->M[8]*z+I->pos[2];return r;}
static v3 xn(Inst*I,f*p){return V(I->M[0]*p[0]+I->M[1]*p[1]+I->M[2]*p[2],I->M[3]*p[0]+I->M[4]*p[1]+I->M[5]*p[2],I->M[6]*p[0]+I->M[7]*p[1]+I->M[8]*p[2]);}
static f noi(f x,f y){x=x-floorf(x);y=y-floorf(y);f X=x*NS,Y=y*NS;int i=(int)X,j=(int)Y;f a=X-i,b=Y-j;i&=NS-1;j&=NS-1;int i1=(i+1)&(NS-1),j1=(j+1)&(NS-1);
 return (noise[j*NS+i]*(1-a)+noise[j*NS+i1]*a)*(1-b)+(noise[j1*NS+i]*(1-a)+noise[j1*NS+i1]*a)*b;}
static v3 env(v3 d,int blur){f u=atan2f(d.x,-d.z)/6.2831853f+.5f,w=.5f-asinf(cl(d.y,-1,1))/3.14159265f;f X=u*PW,Y=w*PH;int i=(int)X,j=(int)Y;f a=X-i,b=Y-j;i=((i%PW)+PW)%PW;if(j<0)j=0;if(j>PH-2)j=PH-2;int i1=(i+1)%PW;
 f*A=pano+blur*(size_t)PW*PH*3;f o[3];for(int c=0;c<3;c++)o[c]=(A[(j*PW+i)*3+c]*(1-a)+A[(j*PW+i1)*3+c]*a)*(1-b)+(A[((j+1)*PW+i)*3+c]*(1-a)+A[((j+1)*PW+i1)*3+c]*a)*b;return V(o[0],o[1],o[2]);}
/* Filter the occlusion test, not the blocker depth. Sub-texel coverage
   keeps the penumbra stable when the camera or the light origin moves. */
static inline f coverage(const f *map,f x,f y,f z){
 int i=(int)x,j=(int)y;
 f a=x-i,b=y-j;
 const f *m=map+j*SM+i;
 return ((m[0]>z)*(1-a)+(m[1]>z)*a)*(1-b)
       +((m[SM]>z)*(1-a)+(m[SM+1]>z)*a)*b;
}
static f shadow(int k,v3 p,f bias){
 Lt*l=&L[k];v3 q=sub(p,l->c);
 f x=(dot(q,l->r)/l->ext*.5f+.5f)*SM-.5f;
 f y=(dot(q,l->u)/l->ext*.5f+.5f)*SM-.5f,z=dot(q,l->d)-bias;
 if(x<9||y<9||x>SM-10||y>SM-10)return 1;
 f R=fminf(6.8f,(k?.164f:.123f)/l->ext*.5f*SM);
 const f *m=smap[k];
 int X=(int)(x+.5f),Y=(int)(y+.5f),r=(int)(R*.79f+.5f);
 int c=Y*SM+X;
 int h=(m[c]>z)+(m[c+r]>z)+(m[c-r]>z)+(m[c+r*SM]>z)+(m[c-r*SM]>z);
 if(h==5)return 1;
 if(h==0)return 0;
 /* Three concentric rings, with the sample pattern fixed to the pitch. */
 static const f disk[16][2]={
   { .22f, .09f},{-.22f,-.09f},{ .09f,-.22f},{-.09f, .22f},
   { .47f, .33f},{-.47f,-.33f},{ .33f,-.47f},{-.33f, .47f},
   { .86f, .18f},{-.86f,-.18f},{ .18f,-.86f},{-.18f, .86f},
   { .49f, .72f},{-.49f,-.72f},{ .72f,-.49f},{-.72f, .49f}};
 f light=0;
 for(int i=0;i<16;i++)light+=coverage(m,x+R*disk[i][0],y+R*disk[i][1],z);
 return light*(1.f/16.f);
}
static f ggx(f nh,f a){f a2=a*a,d=nh*nh*(a2-1)+1;return a2/(3.14159f*d*d+1e-6f);}
static const v3 LC[2]={{3.5f,3.29f,2.95f},{.71f,.93f,1.34f}};
static v3 IC[12];
static v3 shade(v3 p,v3 n,v3 v,v3 alb,f rough,f metal,f ao,f coat,f reflectance){
 v3 o; f up=n.y*.5f+.5f; v3 amb=V(.07f+.11f*up,.10f+.14f*up,.10f+.23f*up); o=V(alb.x*amb.x*ao*(1-metal),alb.y*amb.y*ao*(1-metal),alb.z*amb.z*ao*(1-metal));
 f nv=cl(dot(n,v),0,1),fr=powf(1-nv,5);
 for(int k=0;k<2;k++){v3 l=mul(L[k].d,-1);f nl=dot(n,l);if(nl<=0)continue;f s=shadow(k,add(p,mul(n,.10f)),.11f)*ss(0,.14f,nl);if(s<=0)continue;v3 h=nrm(add(l,v));f nh=cl(dot(n,h),0,1);
  f sp=ggx(nh,rough*rough)*reflectance*nl*(1-metal); f sc=coat*ggx(nh,.02f)*.012f*nl; f me=metal*ggx(nh,rough*rough)*.25f*nl; f a=ao*.4f+.6f;
  o.x+=s*a*LC[k].x*(alb.x*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.x);o.y+=s*a*LC[k].y*(alb.y*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.y);o.z+=s*a*LC[k].z*(alb.z*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.z);}
 if(coat<=0&&metal<=0)return o;
 v3 rf=sub(mul(n,2*dot(n,v)),v);v3 e=env(rf,1);if(rf.y<0){f g=cl(-rf.y*3,0,1);e=V(e.x*(1-g)+.02f*g,e.y*(1-g)+.06f*g,e.z*(1-g)+.02f*g);}
 f F=(.035f+.55f*fr)*coat*ao*(.25f+.75f*up); o.x+=e.x*(F*(1-metal)+metal*alb.x*ao);o.y+=e.y*(F*(1-metal)+metal*alb.y*ao);o.z+=e.z*(F*(1-metal)+metal*alb.z*ao);
 if(coat>0){f g=up*up*ao*fminf(1.f,coat/.06f);o.x+=fr*.12f*g;o.y+=fr*.15f*g;o.z+=fr*.2f*g;} return o;}
/* Atlas material 85/255 is fabric. Keep the dark trim, lettering, boots,
   skin and both keeper kits. Compute ink coverage after the mip blend so
   embroidery edges and cloth folds survive close-ups and long shots. */
static inline void forma_renk(const Inst *t,f *q){
 if(q[3]<.31f||q[3]>.36f)return;
 const f *shirt=t->pal[2];
 if(shirt[0]>.80f && shirt[1]>.80f && shirt[2]>.80f){
   /* White base mixed with 12/30/5c navy ink. */
   f w=cl((q[0]-(18.f/92.f)*q[2])/(.954f-(18.f/92.f)*.969f),0,1.1f);
   q[0]=fmaxf(.012f,q[0]-.883f*w);
   q[1]=fmaxf(0,q[1]-.196f*w);
   q[2]=fmaxf(0,q[2]-.117f*w);
 }else if(shirt[0]>.40f && shirt[1]<.025f && shirt[2]<.035f){
   /* Crimson base, white print and dark burgundy piping. */
   f red=q[0]-q[1], w=cl(red/.663f,0,1.13f)*ss(.17f,.33f,red);
   q[0]=fminf(1,q[0]+.183f*w);
   q[1]=fminf(1,q[1]+.305f*w);
   q[2]=fmaxf(0,q[2]-.060f*w);
 }
}
/* cizgiler */
static f seg(f x,f c,f hw,f fw){return cl((hw+fw*.5f-fabsf(x-c))/fw,0,1)*cl(2*hw/fw,0,1);}
static f lines(f x,f z,f fx,f fz){f hw=.085f,o=0;f ax=fabsf(x);
 #define UU(e) o=fmaxf(o,e)
 f inx=ax<34.13f;f inz=z>-.13f&&z<104.f;
 if(inx){UU(seg(z,0,hw,fz));UU(seg(z,52,hw,fz));} if(inz)UU(seg(ax,34,hw,fx));
 if(ax<20.13f)UU(seg(z,16.5f,hw,fz)); if(z>0&&z<16.6f)UU(seg(ax,20,hw,fx)); if(ax<11.13f)UU(seg(z,6,hw,fz)); if(z>0&&z<6.1f)UU(seg(ax,11,hw,fx));
 f fw=fmaxf(fx,fz); f d=hypotf(x,z-11); if(z>16.5f)UU(seg(d,9.15f,hw,fw)); UU(cl((.28f+fw*.5f-d)/fw,0,1)); d=hypotf(x,z-52);UU(seg(d,9.15f,hw,fw));UU(cl((.28f+fw*.5f-d)/fw,0,1)); return o;}
typedef struct{f eye[3],tgt[3],fov,focus,apert,roll,exposure,sat; f gl[4]; int gw,gh; f ball[3],ballR[9],ballr; f netk[3],nett; int ni; f lc[3],lext; f bordt; f fade; f cosku;}Sc;
static f *col,*dep;static int CW,CH;static G*gb;
static inline f netpat(f u,f w,f fw){f s=.30f;f a=fabsf(u/s-roundf(u/s))*s,b=fabsf(w/s-roundf(w/s))*s;f hw=.0095f;f k=cl(2*hw/fw,0,1);return fmaxf(cl((hw+fw*.5f-a)/fw,0,1),cl((hw+fw*.5f-b)/fw,0,1))*k;}
static inline f hsh(int a,int b,int c){uint32_t h=(uint32_t)a*374761393u+(uint32_t)b*668265263u+(uint32_t)c*2147483647u;h=(h^(h>>13))*1274126177u;h^=h>>16;return (h&0xffffff)/16777216.f;}
/* V6 goal-mode clock is relative, including for a seek or a replay. Read-only
   for every sample in a frame. The 128 existing spectator tiles stay intact. */
typedef struct {f rise,sway,scarf,energy;} Fan;
static Fan fans[4][2][16][384];
static int lifted[128];

static inline f fan_delay(int side,int deck,int row,f x){
 /* First the block behind the near goal, then the wings and upper tier. */
 f travel=side==0?fabsf(x):side==3?150.f+fabsf(x):44.f+fabsf(x+10.f);
 return .065f+.0061f*travel+.022f*row+.39f*deck;
}

static inline Fan fan_motion(int side,int deck,int row,int seat,f age){
 int seed=side*7+deck;
 f x=(seat+.5f-.5f*(row&1))*.92f;
 f a=hsh(seat,row,seed+89), b=hsh(seat,row,seed+113);
 f elapsed=age-fan_delay(side,deck,row,x)-.22f*a;
 f cheer=ss(0,.18f,elapsed)*(1.f-ss(3.1f+b,7.7f,elapsed));
 f rise=0.f;
 if(elapsed>0.f){
   /* A ballistic take-off and landing, with feet on the ground for part
      of each cycle. Local chants synchronize the first bounce only. */
   f beat=elapsed/(.56f+.14f*b);
   f u=cl((beat-floorf(beat))/.76f,0,1);
   rise=4.f*u*(1.f-u)*(.31f+.34f*b)*expf(-.24f*elapsed);
 }
 f weight=a>.14f?1.f:.30f;
 Fan out={(rise+.125f*cheer)*weight,
          cheer*(.10f+.06f*b)*sinf(5.4f*elapsed+1.8f*a+.16f*x)*weight,
          cheer*(.05f+.045f*b)*sinf(7.f*elapsed+.3f*x),
          weight*cheer};
 return out;
}

static void fan_frame(f age){
 Tex*tx=&TX[63];
 for(int i=0;i<128;i++){
   int left=0,right=0;
   /* Detect both raised hands from the existing, shuffled atlas instead
      of assuming a particular index order or substituting a new person. */
   for(int j=1;j<=5;j++){
     int y=(i/16*tx->h)/8+j*tx->h/(8*32);
     for(int k=1;k<31;k++){
       int x=(i%16*tx->w)/16+k*tx->w/(16*32);
       if(tx->c[0][4*(y*tx->w+x)+3]>100){left|=k<10;right|=k>22;}
     }
   }
   lifted[i]=left&&right;
 }
 for(int q=0;q<4;q++)for(int e=0;e<2;e++)for(int r=0;r<16;r++)
   for(int c=-192;c<192;c++)fans[q][e][r][c+192]=fan_motion(q,e,r,c,age);
}

static inline v3 fan_colors(f u,f v,int reverse){
 int stripe=(int)floorf(u*11);
 int navy=((stripe&1)^reverse)||v<.10f||v>.90f;
 return navy?V(.018f,.055f,.115f):V(.02f,.84f,.90f);
}

/* A pole is held by a front-row fan. The trailing edge responds later
   than the hoist. Give each bank its own timing and keep stairways clear. */
static int fan_flag(int q,int e,int r,f x,f h,f age,f footprint,v3*rgb){
 if(r%5!=2||h<.8f)return 0;
 int block=(int)floorf(x/(26*.92f));
 f seed=hsh(block,r,q+e*17+780);
 if(seed<.41f&&!(q==0&&block==0&&r==2&&!e))return 0;
 f base=(block*26+(r==2?6.f:10.f+seed*7.f))*.92f;
 f t=age-fan_delay(q,e,r,base)-.12f*seed,up=ss(.03f,.44f,t)*(1-ss(4.f+seed,7.7f,t));
 if(up<.01f)return 0;
 f phase=t*5.f+seed*23.f, tilt=.44f*sinf(phase)*up;
 f high=.87f+up*(2.16f+.14f*cosf(phase*2.f));
 f pole=base+(h-.84f)*tilt;
 if(h<high&&fabsf(x-pole)<.025f){*rgb=V(.57f,.62f,.7f);return 1;}
 f u=(x-pole)/(3.5f+.14f*sinf(phase));
 if(u<=0.f||u>=1.f)return 0;
 f wave=u*.13f*sinf(10.f*u-1.8f*phase);
 f v=(high-h+wave-.13f*u*u)/(.86f*up);
 if(v<=0.f||v>=1.f)return 0;
 if(q>1)u=1-u;
 if(TX[60].w){
    f z[4];
    f mip=log2f(fmaxf(footprint*TX[60].w/3.5f,1.f));
    tsam(&TX[60],u,v,mip,z);
    *rgb=V(z[0]*z[0],z[1]*z[1],z[2]*z[2]);
 }else *rgb=fan_colors(u,v,(int)(seed>.5f));
 *rgb=mul(*rgb,1.2f+.26f*cosf(10.f*u-1.8f*phase));
 return 1;
}
/* her seyirci kendi koltugunda duran ayri figur: siralar arasinda gercek derinlik, ziplama ve el cirpma */
static v3 tribun(v3 eye,v3 d,f best,int q,int e,f sa,f sv,f pxu,f zaman,f cosku){
 int goal=cosku>=2.f;
 f age=cosku-2.f;
 if(goal){
  f t=age-fan_delay(q,e,(int)(sv/1.30f),sa);
  cosku=.28f+.72f*ss(0,.31f,t)*(1.f-ss(3.8f,7.9f,t));
 }
 const f D=1.30f,SW=.92f,HP=2.02f,GN=.78f;f k=e?.78f:.58f,y0=e?16.6f-.78f*20:1.9f,sm=e?20:0;f s0=q==0?-eye.z-10:q==1?eye.x-44:q==2?-eye.x-44:eye.z-114,sd=q==0?-d.z:q==1?d.x:q==2?-d.x:d.z;f a0=q==0||q==3?eye.x:eye.z,ad=q==0||q==3?d.x:d.z;
 f A=0,o[3]={0,0,0};int r1=(int)floorf(sv/D);Tex*tx=&TX[63];
 if(sd>1e-4f){f cs=fmaxf(sd/sqrtf(sd*sd+ad*ad),.42f);f yw=GN/cs;int nn=(int)ceilf(yw/SW);f lod=cl(log2f(fmaxf(pxu*best*(tx->h/8)/HP*.9f,1e-3f)),0,3.4f);int l=(int)(lod+.05f);
  for(int r=r1-4;r<=r1&&A<.96f;r++){if(r<0)continue;f s=sm+r*D+.5f*D;f t=(s-s0)/sd;if(t<=0)continue;f h=eye.y+t*d.y-(y0+k*(s-.5f*D));if(h<0||h>3.0f+.42f*cosku)continue;f aa=a0+t*ad;
   if(goal){
    v3 cloth;
    if(fan_flag(q,e,r,aa,h,age,pxu*best,&cloth)){
     f w=1-A; o[0]+=cloth.x*w; o[1]+=cloth.y*w; o[2]+=cloth.z*w; A=1; continue;
    }
   }
   {Tex*pt=&TX[62];int bi=(int)floorf(aa/SW/26);f hb=hsh(bi,r,q*7+e+501);if(pt->w&&hb<.085f){f cb=(bi*26+14.2f)*SW,pw=3.1f+hb*8,uu=(aa-cb)/(2*pw)+.5f;if(uu>0&&uu<1){if(q>1)uu=1-uu;f dl=.05f*sinf(zaman*2.3f+hb*400+uu*5)+.30f*cosku*fabsf(sinf(zaman*4+hb*90)),vv=(h-1.32f-dl)/(pw*.46f);if(vv>0&&vv<1){int no=(int)(hsh(bi,r,q+e*5+77)*7.99f);f z[4];f lp=cl(log2f(fmaxf(pxu*best*1024/(2*pw),1e-3f)),0,5);tsam(pt,((no&1)+cl(uu,.004f,.996f))*.5f,((no>>1)+cl(1-vv,.01f,.99f))*.25f,(int)(lp+.3f),z);f g=(.80f+.14f*sinf(uu*17+zaman*2+hb*50))*1.05f;f w=1-A;for(int m=0;m<3;m++)o[m]+=w*powf(z[m],2.2f)*g;A=1;continue;}}}}f of=(r&1)*.5f;int c0=(int)floorf(aa/SW+of);
   for(int j=-nn;j<=nn&&A<.96f;j++){int c=c0+j;int bl=((c%26)+26)%26;if(bl<2)continue;f h1=hsh(c,r,q*7+e);if(h1<.05f)continue;f h2=hsh(c,r,q*7+e+31),h3=hsh(c,r,q*7+e+77);f cx=(c+.5f-of+(h2-.5f)*.18f)*SW;Fan fan={0};
     if(goal&&r<16&&c>=-192&&c<192){
       fan=fans[q][e][r][c+192];cx+=fan.sway;
     }
     f u=(aa-cx)/(2*yw)+.5f;if(u<=.01f||u>=.99f)continue;
     f zp=h3>.62f?(.20f+.22f*cosku)*fabsf(sinf(zaman*(3.4f+h2*1.6f)+h1*40)):.035f*sinf(zaman*2.1f+h1*40)+.40f*cosku*fabsf(sinf(zaman*(4.2f+h2*1.8f)+h1*40));if(goal)zp=zp*(1-.88f*fan.energy)+fan.rise;
     f v=(h-zp)/(HP*(.92f+.14f*h2));if(v<=.01f||v>=.99f)continue;int id=(int)(h2*127.99f);
     if(goal&&lifted[id]&&h1<.53f&&fan.energy>.01f){
       f top=.939f+fan.scarf*(u-.5f)-.098f*(1-fan.energy);
       f sy=(top-v)/(.068f*fan.energy);
       if(sy>0&&sy<1&&u>.048f&&u<.952f){
         v3 sc=fan_colors(u,sy,h1>.22f);
         f w=1-A;o[0]+=sc.x*w;o[1]+=sc.y*w;o[2]+=sc.z*w;A=1;continue;
       }
     }
     if(h3>.5f)u=1-u;f z[4];tsam(tx,((id&15)+u)/16.f,((id>>4)+1-v)/8.f,l,z);if(z[3]<.02f)continue;
     f g=(.42f+.62f*hsh(c,r,q+99))*(.50f+.55f*cl(v*1.35f,0,1));f w=(1-A);for(int m=0;m<3;m++){f y_=z[m]/z[3];o[m]+=w*z[3]*powf(cl(y_,0,1),2.2f)*g;}A+=w*z[3];}}}
 f rr=sv/D-r1;f bs=rr<.28f?.050f:.020f;int bl=(((int)floorf(sa/SW)%26)+26)%26;if(bl<2)bs=rr<.5f?.10f:.055f;f w=1-A;f g=(.29f+.12f*cosku)*(e?.60f:1.f);
 /* Banked seats in shadow, lit by the stadium fascia. */
 f edge=expf(-.46f*fabsf(sv-(e?0.f:20.f)));
 f blink=0;
 if(sa>-130&&sa<130&&sv>1.1f){
    f dx=remainderf(sa,1.1f),dy=remainderf(sv,.94f);
    f id=hsh((int)roundf(sa/1.1f),(int)roundf(sv/.94f),q);
    if(id<.034f+cosku*.037f){
      f R=.048f+cl(pxu*best,0,.13f);
      f pulse=fmaxf(0,cosf(4.1f*zaman+id*2308.f));
      blink=cl(1-(dx*dx+dy*dy)/(R*R),0,1)*pulse*pulse*2.3f;
    }
 }
 return add(V((o[0]+w*bs*.7f)*g*.77f,(o[1]+w*bs*.95f)*g,(o[2]+w*bs*1.25f)*g*1.23f),
            V(.78f*blink+.001f,.91f*blink+.004f+.013f*edge,blink+.011f+.023f*edge));}
int render(Sc*S,Inst*I,uint8_t*gt,uint8_t*out,int W,int H){
 if(S->cosku>=2.f&&TX[63].w)fan_frame(S->cosku-2.f);
 int w=W*2,h=H*2; if(CW!=W){CW=W;CH=H;gb=malloc(sizeof(G)*(size_t)w*h);col=malloc(sizeof(f)*3*(size_t)W*H);dep=malloc(sizeof(f)*(size_t)W*H);for(int k=0;k<2;k++)smap[k]=malloc(sizeof(f)*SM*SM);
  int c=0;f t=1.618034f;for(int a=-1;a<2;a+=2)for(int b=-1;b<2;b+=2){IC[c++]=nrm(V(0,a,b*t));IC[c++]=nrm(V(a,b*t,0));IC[c++]=nrm(V(b*t,0,a));}}
 v3 lp[2]={nrm(V(.55f,1.0f,.50f)),nrm(V(-.75f,.75f,-.62f))};
 for(int k=0;k<2;k++){L[k].d=mul(lp[k],-1);L[k].r=nrm(crs(V(0,1,0),L[k].d));L[k].u=crs(L[k].d,L[k].r);L[k].c=V(S->lc[0],S->lc[1],S->lc[2]);L[k].ext=S->lext;for(int i=0;i<SM*SM;i++)smap[k][i]=1e9f;}
 v3 eye=V(S->eye[0],S->eye[1],S->eye[2]),fw=nrm(sub(V(S->tgt[0],S->tgt[1],S->tgt[2]),eye)),r=nrm(crs(fw,V(0,1,0))),u=crs(r,fw);
 {f c=cosf(S->roll),s=sinf(S->roll);v3 r2=add(mul(r,c),mul(u,s));u=sub(mul(u,c),mul(r,s));r=r2;}
 f fl=h*.5f/tanf(S->fov*.5f); for(size_t i=0;i<(size_t)w*h;i++){gb[i].z=1e9f;gb[i].inst=-1;}
 static f*tv=0;static int tvn=0;
 for(int q=0;q<S->ni;q++){Inst*T=&I[q];Mesh*m=&ME[T->mesh];if(tvn<m->nv){tvn=m->nv;tv=realloc(tv,sizeof(f)*3*tvn);}
  for(int k=0;k<3;k++){ int sw=k<2?SM:w,sh=k<2?SM:h;
   for(int i=0;i<m->nv;i++){v3 p=xf(T,m->v+i*3);if(k<2){v3 d=sub(p,L[k].c);tv[i*3]=(dot(d,L[k].r)/L[k].ext*.5f+.5f)*SM;tv[i*3+1]=(dot(d,L[k].u)/L[k].ext*.5f+.5f)*SM;tv[i*3+2]=dot(d,L[k].d);}
     else{v3 d=sub(p,eye);f z=dot(d,fw);tv[i*3+2]=z;if(z>.05f){tv[i*3]=w*.5f+fl*dot(d,r)/z;tv[i*3+1]=h*.5f-fl*dot(d,u)/z;}}}
   for(int t=0;t<m->nt;t++){f*a=tv+m->t[t*3]*3,*b=tv+m->t[t*3+1]*3,*c=tv+m->t[t*3+2]*3;if(k==2&&(a[2]<.06f||b[2]<.06f||c[2]<.06f))continue;
    f ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(k==2&&ar>=0&&!(T->kes&&t>=T->kes))continue;if(fabsf(ar)<1e-9f)continue;
    f x0=fminf(a[0],fminf(b[0],c[0])),x1=fmaxf(a[0],fmaxf(b[0],c[0])),y0=fminf(a[1],fminf(b[1],c[1])),y1=fmaxf(a[1],fmaxf(b[1],c[1]));
    if(x1<0||y1<0||x0>=sw||y0>=sh)continue;int X0=(int)ceilf(fmaxf(x0-.5f,0)),X1=(int)fminf(x1-.5f,sw-1),Y0=(int)ceilf(fmaxf(y0-.5f,0)),Y1=(int)fminf(y1-.5f,sh-1);f ia=1/ar;
    for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){f px=x+.5f,py=y+.5f;f e1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))*ia,e2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))*ia;if(e1<0||e2<0||e1+e2>1)continue;
      int hair=T->kes&&t>=T->kes;
      if(k<2){
        f z=a[2]+(b[2]-a[2])*e1+(c[2]-a[2])*e2;
        f*s=&smap[k][y*SM+x];
        if(z<*s&&(!hair||hair_covered(T,m,t,e1,e2)))*s=z;
      }else{
        f i0=(1-e1-e2)/a[2],i1=e1/b[2],i2=e2/c[2],z=1/(i0+i1+i2);
        G*g=&gb[(size_t)y*w+x];
        if(z<g->z&&(!hair||hair_covered(T,m,t,i1*z,i2*z))){
          g->z=z;g->u=i1*z;g->v=i2*z;g->tri=t;g->inst=q;
        }
      }
    }
   }
  }
 }
 v3 bc=V(S->ball[0],S->ball[1],S->ball[2]);f br=S->ballr;
 for(int k=0;k<2;k++)if(br>0){v3 d=sub(bc,L[k].c);f cx=(dot(d,L[k].r)/L[k].ext*.5f+.5f)*SM,cy=(dot(d,L[k].u)/L[k].ext*.5f+.5f)*SM,z=dot(d,L[k].d),R=br/L[k].ext*.5f*SM;
  for(int y=cy-R;y<=cy+R;y++)for(int x=cx-R;x<=cx+R;x++)if(x>=0&&y>=0&&x<SM&&y<SM){f a=x-cx,b=y-cy,e=1-(a*a+b*b)/(R*R);if(e>0){f*s=&smap[k][y*SM+x];f q=z-br*sqrtf(e);if(q<*s)*s=q;}}}
 /* diregi golgelere kat */
 v3 PA[3]={{-6,0,0},{6,0,0},{-6,4.4f,0}},PB[3]={{-6,4.4f,0},{6,4.4f,0},{6,4.4f,0}};
 for(int k=0;k<2;k++)for(int s=0;s<3;s++)for(int i=0;i<1200;i++){v3 p=add(PA[s],mul(sub(PB[s],PA[s]),i/1199.f));v3 d=sub(p,L[k].c);int x=(dot(d,L[k].r)/L[k].ext*.5f+.5f)*SM,y=(dot(d,L[k].u)/L[k].ext*.5f+.5f)*SM;f z=dot(d,L[k].d);int R=.12f/L[k].ext*.5f*SM+1;for(int b=-R;b<=R;b++)for(int a=-R;a<=R;a++)if(x+a>=0&&y+b>=0&&x+a<SM&&y+b<SM){f*q=&smap[k][(y+b)*SM+x+a];if(z<*q)*q=z;}}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  G*g4[4]={&gb[(size_t)(2*y)*w+2*x],&gb[(size_t)(2*y)*w+2*x+1],&gb[(size_t)(2*y+1)*w+2*x],&gb[(size_t)(2*y+1)*w+2*x+1]};
  /* Adjacent triangles of the same player can have different materials,
     UV islands and normals. Share shading only within one triangle. */
  int same=1;
  for(int s=1;s<4;s++){
    if(g4[s]->inst!=g4[0]->inst ||
       (g4[0]->inst>=0&&g4[s]->tri!=g4[0]->tri) ||
       fabsf(g4[s]->z-g4[0]->z)>.02f*g4[0]->z){same=0;break;}
  }
  v3 dc0=nrm(add(fw,add(mul(r,(2*x+1-w*.5f)/fl),mul(u,-(2*y+1-h*.5f)/fl))));
  if(br>0){v3 oc=sub(bc,eye);f t=dot(oc,dc0);f d2=dot(oc,oc)-t*t;f m=fabsf(sqrtf(fmaxf(d2,0))-br);if(m<t*3.0f/fl&&t<g4[0]->z*1.2f+1)same=0;}
  if(dc0.z<0||1){ /* direk kenari */ for(int s=0;s<3&&same;s++){v3 ab=sub(PB[s],PA[s]);v3 c=crs(dc0,nrm(ab));f l=sqrtf(dot(c,c));f d=fabsf(dot(sub(PA[s],eye),c))/(l+1e-6f);if(d<.3f)same=0;} if(eye.y>0&&fabsf(dc0.y*(-3.0f-eye.z)/ (dc0.z-1e-6f)+eye.y-1.15f)<.12f)same=0;}
  int ns=same?1:4;f acc[3]={0,0,0},zacc=0;
  for(int s=0;s<ns;s++){f sx=same?2*x+1:2*x+(s&1)+.5f,sy=same?2*y+1:2*y+(s>>1)+.5f;G*g=g4[s];
   v3 dv=add(fw,add(mul(r,(sx-w*.5f)/fl),mul(u,-(sy-h*.5f)/fl)));f il=1/sqrtf(dot(dv,dv));v3 d=mul(dv,il);f best=g->z/il;int kind=g->inst>=0?1:0;if(!kind)best=1e9f; v3 hn=V(0,1,0);f hu=0,hv=0;
   if(br>0){v3 oc=sub(eye,bc);f b=dot(oc,d),c=dot(oc,oc)-br*br,D=b*b-c;if(D>0){f t=-b-sqrtf(D);if(t>0&&t<best){best=t;kind=2;}}}
   if(d.y<-1e-5f){f t=-eye.y/d.y;if(t<best){best=t;kind=3;}}
   {f R=.13f;for(int q=0;q<3;q++){v3 a=PA[q],ab=nrm(sub(PB[q],PA[q]));f len=q<2?4.4f:12;v3 ao=sub(eye,a);v3 dd=sub(d,mul(ab,dot(d,ab))),oo=sub(ao,mul(ab,dot(ao,ab)));f A=dot(dd,dd),B=dot(dd,oo),C=dot(oo,oo)-R*R,D=B*B-A*C;if(D>0){f t=(-B-sqrtf(D))/A;if(t>0&&t<best){v3 pp=add(eye,mul(d,t));f y1=dot(sub(pp,a),ab);if(y1>-(q==2?.13f:0)&&y1<len+.13f){best=t;kind=4;hn=nrm(sub(sub(pp,a),mul(ab,y1)));}}}}}
   /* LED panolar: arka z=-3, yan |x|=37.5 */
   if(d.z<0){f t=(-3.0f-eye.z)/d.z;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&fabsf(p.x)<37.5f){best=t;kind=5;hn=V(0,0,1);hu=(p.x+37.5f)/27.f;hv=1-p.y/1.15f;}}
   else if(!(eye.y>14&&eye.z<-3)){f t=(-3.0f-eye.z)/d.z;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&fabsf(p.x)<37.5f){best=t;kind=6;}}
   {f X=d.x>0?37.5f:-37.5f;f t=(X-eye.x)/d.x;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&p.z>-3&&p.z<108){best=t;kind=5;hn=V(d.x>0?-1:1,0,0);hu=(d.x>0?p.z:108-p.z)/27.f;hv=1-p.y/1.15f;}}
   f sa_=0,sv_=0;int st_=0,sq_=0,se_=0; if(TX[63].w)for(int q=0;q<4;q++){f s0=q==0?-eye.z-10:q==1?eye.x-44:q==2?-eye.x-44:eye.z-114,sd=q==0?-d.z:q==1?d.x:q==2?-d.x:d.z;f a0=q==0||q==3?eye.x:eye.z,ad=q==0||q==3?d.x:d.z; if(s0>0)continue;
     if(sd>1e-5f){f t=-s0/sd,y=eye.y+t*d.y;if(t<best&&y>0&&y<1.9f){best=t;kind=7;st_=0;} t=(20-s0)/sd;y=eye.y+t*d.y;if(t<best&&y>=13.5f&&y<16.6f){best=t;kind=7;st_=2;sa_=(a0+t*ad)*(q>1?-1:1);sv_=(y-13.5f)/3.1f;}}
     for(int e=0;e<2;e++){f k=e?.78f:.58f,y0=e?16.6f-.78f*20:1.9f,sm=e?20:0,sM=e?36:20;f den=d.y-k*sd;if(fabsf(den)<1e-6f)continue;f t=(y0+k*s0-eye.y)/den;if(t<=0||t>=best)continue;f s=s0+t*sd;if(s<sm||s>sM)continue;best=t;kind=7;st_=1;sq_=q;se_=e;sa_=a0+t*ad;sv_=s-sm;}
     if(d.y>1e-4f){f t=(31.5f-eye.y)/d.y,s=s0+t*sd;if(t<best&&s>9.f&&s<60){best=t;kind=7;st_=3;sa_=a0+t*ad;sv_=s-9.f;}} if(sd>1e-5f){f t=(9.f-s0)/sd,y=eye.y+t*d.y;if(t<best&&y>=31.5f&&y<34.2f){best=t;kind=7;st_=4;sa_=a0+t*ad;sv_=(y-31.5f)/2.7f;}}}
   v3 p=add(eye,mul(d,best)),v=mul(d,-1),c;f zz=best;
   if(kind==0){f e_=cl(d.y*1.3f,0,1);c=V(.016f-.010f*e_,.030f-.020f*e_,.062f-.040f*e_);zz=140;}
   else if(kind==1){Inst*T=&I[g->inst];Mesh*m=&ME[T->mesh];int*t=m->t+g->tri*3;f b1,b2;if(same){b1=.5f*(g4[0]->u+g4[3]->u);b2=.5f*(g4[0]->v+g4[3]->v);}else{b1=g->u;b2=g->v;}f b0=1-b1-b2;
     f ln[3],lpz[3];for(int q=0;q<3;q++){ln[q]=m->n[t[0]*3+q]*b0+m->n[t[1]*3+q]*b1+m->n[t[2]*3+q]*b2;lpz[q]=m->v[t[0]*3+q]*b0+m->v[t[1]*3+q]*b1+m->v[t[2]*3+q]*b2;}
     v3 n=nrm(xn(T,ln));f ao=m->a[t[0]]*b0+m->a[t[1]]*b1+m->a[t[2]]*b2;int pt=(int)m->p[t[0]];f*pc=T->pal[pt];v3 al=V(pc[0],pc[1],pc[2]);
     f ro=pt==0?.55f:pt==1?.6f:pt==2||pt==3?.5f:.35f,me=0,co=pt==6?1.f:pt==5?.9f:.55f;
     if(T->mat>0){me=T->mat;ro=.28f;co=1;}
     if(pt==2&&T->num>=0&&ln[2]<-.12f){f uu=.5f-lpz[0]/.27f*-1.f,vv=(T->numy-lpz[1])/.29f;uu=1-uu;uu=1-uu;uu=.5f-lpz[0]/.27f;if(uu>0&&uu<1&&vv>0&&vv<1){int i=uu*(NW-1),j=vv*(NH-1);f k=nums[T->num*NW*NH+j*NW+i]/255.f;al=V(al.x*(1-k)+T->pal[8][0]*k,al.y*(1-k)+T->pal[8][1]*k,al.z*(1-k)+T->pal[8][2]*k);}}
     if(T->mat>0&&T->num>=100){f uu=lpz[0]*.5f+.5f,vv=.5f-lpz[1]*.5f;int i=cl(uu,0,1)*(BW>0?511:0),j=cl(vv,0,1)*511;(void)i;(void)j;}
     if(T->doku){
     int head=m->face&&t[0]>=m->head;
     int material=head?m->headtex:T->doku-1;
     Tex*tx=&TX[material];f*U=m->uv;f uu=U[t[0]*2]*b0+U[t[1]*2]*b1+U[t[2]*2]*b2,vv=U[t[0]*2+1]*b0+U[t[1]*2+1]*b1+U[t[2]*2+1]*b2;v3 a_=V(m->v[t[0]*3],m->v[t[0]*3+1],m->v[t[0]*3+2]),e1_=sub(V(m->v[t[1]*3],m->v[t[1]*3+1],m->v[t[1]*3+2]),a_),e2_=sub(V(m->v[t[2]*3],m->v[t[2]*3+1],m->v[t[2]*3+2]),a_),cr_=crs(e1_,e2_);f de_=fabsf((U[t[1]*2]-U[t[0]*2])*(U[t[2]*2+1]-U[t[0]*2+1])-(U[t[2]*2]-U[t[0]*2])*(U[t[1]*2+1]-U[t[0]*2+1]));f dens=sqrtf(de_*tx->w*(f)tx->h/(sqrtf(dot(cr_,cr_))+1e-9f));f lod=-.35f+log2f(fmaxf(best/fl*(same?2.f:1.f)/T->scale*cl(dens,200,9000),1e-3f))+.15f;f q[4],q2[4];int l0=lod>0?(int)lod:0;tsam(tx,uu,vv,l0,q);if(lod>0){tsam(tx,uu,vv,l0+1,q2);f k=lod-l0;for(int e=0;e<4;e++)q[e]=q[e]*(1-k)+q2[e]*k;}
      int sacmi=T->kes&&g->tri>=T->kes;
      if(!sacmi&&uu*tx->w<tx->h)forma_renk(T,q);
      f amount=0.f;
      int fan=T->num<=-6 && T->num>=-9;
      int face_tex=fan?59:61;
      /* Tribün kıyafetinin deseni deriye bağlanır. Kol kalkınca çizgiler kaymaz. */
      if(!sacmi && T->num<=-6 && T->num>=-15 && uu*tx->w<tx->h && q[3]<.44f){
        int code=-T->num-6;
        f col[10][3]={{.04,.65,.73},{.095,.14,.25},{.95,.53,.07},{.94,.94,.95},
           {.45,.46,.57},{.035,.41,.46},{.15,.18,.28},{.27,.58,.85},{.64,.42,.22},{.10,.31,.5}};
        f line=0.f;
        if(fan && m->face){
          f *A=m->face+3*t[0],*B=m->face+3*t[1],*C=m->face+3*t[2];
          f x0=A[0]*b0+B[0]*b1+C[0]*b2,y0=A[1]*b0+B[1]*b1+C[1]*b2;
          f diag=y0+.43f*fabsf(x0);
          if(code==0) line=ss(.045f,.034f,fabsf(diag-1.34f))+.65f*ss(.008f,.005f,fabsf(diag-1.27f));
          if(code==1) line=ss(.028f,.023f,fabsf(x0+.086f))+.44f*ss(.008f,.005f,fabsf(x0+.038f));
          if(code==2) line=ss(.047f,.042f,fabsf(y0-1.317f))+.7f*ss(.012f,.009f,fabsf(y0-1.397f));
          if(code==3) line=ss(.026f,.022f,fabsf(diag-1.44f))+.67f*ss(.01f,.007f,fabsf(diag-1.37f));
          if(y0<.95f)code=4;
        }
        f trim[3]={.03f,.14f,.24f};
        if(code==1||code==3){trim[0]=.045f;trim[1]=.72f;trim[2]=.75f;}
        for(int j=0;j<3;j++)q[j]=col[code][j]*(1.f-line)+trim[j]*line;
      }
      if(fan && T->num<=-8 && sacmi){
        f gray=.47f+.39f*(q[0]+q[1]+q[2])/3.f;
        q[0]=gray;q[1]=gray;q[2]=gray*1.03f;
      }
      if(head && !sacmi && TX[face_tex].w){
        f *A=m->face+3*t[0],*B=m->face+3*t[1],*C=m->face+3*t[2];
        amount=cl(A[2]*b0+B[2]*b1+C[2]*b2,0,1);
        if(amount>0){
          f px=A[0]*b0+B[0]*b1+C[0]*b2,py=A[1]*b0+B[1]*b1+C[1]*b2;
          f col[4],coarse[4],lev=cl(log2f(fmaxf(.01f,2200.f*best/(fl*T->scale)))-.40f,0.f,5.f);
          tsam(&TX[face_tex],px,py,lev,col);tsam(&TX[face_tex],px,py,lev+1.f,coarse);
          for(int j=0;j<3;j++){
            f face=col[j]+(coarse[j]-col[j])*(lev-floorf(lev));
            q[j]+=amount*(face-q[j]);
          }
        }
      }
      al=V(powf(q[0],2.2f),powf(q[1],2.2f),powf(q[2],2.2f));
      if(!sacmi && ao<.9999f) al=mul(al,cl(ao,.05f,1.f));
      {f k_=dot(n,v);if(k_<.04f)n=nrm(add(n,mul(v,.04f-k_)));}
      f mt=q[3];
      int skin=!sacmi&&mt>=.45f&&mt<.8f, fabric=!sacmi&&mt<.45f;
      if(lod<4.2f&&!sacmi&&tx->n){
        Tex *ntx=&TX[64+material];
        f nlod=fmaxf(0,lod-log2f((f)tx->h/ntx->h));
        f nn[4];tsam(ntx,uu,vv,nlod,nn);
        if(nlod>0.f){
          f nn2[4],mix=nlod-floorf(nlod);tsam(ntx,uu,vv,nlod+1.f,nn2);
          for(int j=0;j<2;j++)nn[j]+=(nn2[j]-nn[j])*mix;
        }
        f nx=nn[0]*2-1,ny=nn[1]*2-1;
        f gu=(4.2f-cl(lod,1.2f,4.2f))/3.f*(skin?.94f:1.25f)*(1-.82f*amount);
        f du1=U[t[1]*2]-U[t[0]*2],dv1=U[t[1]*2+1]-U[t[0]*2+1];
        f du2=U[t[2]*2]-U[t[0]*2],dv2=U[t[2]*2+1]-U[t[0]*2+1];
        f de=du1*dv2-du2*dv1;
        if(fabsf(de)>1e-12f){
          v3 tg=mul(sub(mul(e1_,dv2),mul(e2_,dv1)),1/de);
          v3 bt=mul(sub(mul(e2_,du1),mul(e1_,du2)),1/de);
          f ta[3]={tg.x,tg.y,tg.z},ba[3]={bt.x,bt.y,bt.z};
          /* Re-orthogonalize skinned tangents against the smooth normal,
             retaining handedness on mirrored UV islands. Atlas V is flipped. */
          v3 tw=xn(T,ta);
          tw=nrm(sub(tw,mul(n,dot(n,tw))));
          v3 bw=crs(n,tw);
          if(dot(bw,xn(T,ba))<0)bw=mul(bw,-1);
          n=nrm(add(n,add(mul(tw,nx*gu),mul(bw,-ny*gu))));
        }
      }
      ro=sacmi?.70f:skin?.58f:fabric?.80f:.36f;
      co=sacmi?.02f:skin?.04f:fabric?.06f:.5f;
      ao=.55f+.45f*cl(n.y*.5f+.6f,0,1);
      c=shade(p,n,v,al,ro,0,ao,co,skin?.032f:.045f);
      if(amount>0.f)c=add(mul(c,1.f-.22f*amount),mul(al,amount*.38f));
      if(fabric){
        f w=1-cl(dot(n,v),0,1);w=w*w*w*.10f;
        c=add(c,V(w*(al.x+.15f),w*(al.y+.15f),w*(al.z+.18f)));
      }
      if(skin){
        f w=cl(dot(n,mul(L[0].d,-1))*.5f+.5f,0,1);
        c=add(c,V(al.x*.11f*w,al.y*.045f*w,al.z*.03f*w));
      }
     }
     else{c=shade(p,n,v,al,ro,me,ao,co,.045f);c=add(c,pt==6?V(T->glow[0],T->glow[1],T->glow[2]):V(0,0,0));}}
   else if(kind==2){v3 n=nrm(sub(p,bc));f*R=S->ballR;v3 q=V(R[0]*n.x+R[3]*n.y+R[6]*n.z,R[1]*n.x+R[4]*n.y+R[7]*n.z,R[2]*n.x+R[5]*n.y+R[8]*n.z);f m1=-1,m2=-1;for(int i=0;i<12;i++){f k=dot(q,IC[i]);if(k>m1){m2=m1;m1=k;}else if(k>m2)m2=k;}
     f fwp=best/fl*2/br;f ang=acosf(cl(m1,-1,1));int ic=0;for(int i=1;i<12;i++)if(dot(q,IC[i])>dot(q,IC[ic]))ic=i;v3 tb=nrm(crs(IC[ic],fabsf(IC[ic].y)<.8f?V(0,1,0):V(1,0,0))),bb=crs(IC[ic],tb);f az=atan2f(dot(q,bb),dot(q,tb));
     f yr=.275f+.110f*cosf(3*az+ang*7.5f);f k=1-ss(yr-fwp,yr+fwp,ang);f yr2=yr+.055f,k2=(1-ss(yr2-fwp,yr2+fwp,ang))*(1-k);f sm=1-ss(.010f,.018f+fwp,fabsf(m1-m2)*.6f);v3 kr_=ic%3==0?V(.003f,.26f,.29f):ic%3==1?V(.004f,.014f,.049f):V(.99f,.182f,.012f);
     v3 al=V(.88f*(1-k)+kr_.x*k,.885f*(1-k)+kr_.y*k,.90f*(1-k)+kr_.z*k);al=mul(al,(1-sm*.55f)*(1-k2*.32f));
     c=shade(p,n,v,al,.38f,0,.35f+.65f*cl(n.y*.7f+.65f,0,1),.9f,.045f);}
   else if(kind==3){f t=best;f fwx=t/fl*2.0f,fwz=fwx/fmaxf(-d.y,.03f);if(fwz>4)fwz=4;f ca=fabsf(d.x),cz=fabsf(d.z),cs=ca+cz+1e-6f;f fx=fwx+(fwz-fwx)*(ca/cs),fz=fwx+(fwz-fwx)*(cz/cs);
     int on=fabsf(p.x)<37.5f&&(p.z>-3||(eye.y>14&&eye.z<-3)); /* dizilis ekrani: kale arkasi da cim */
     /* Cut direction follows the field. Long and transverse passes, wheel
        seams, blades and wear are filtered in world space, even in replays. */
     f patch=noi(p.x*.00058f+.24f,p.z*.00086f+.17f)-.5f;
     f brush=(noi(p.x*.0011f+.4f,p.z*.007f)-.5f)/(1+fz*6.f+fx);
     f turf=(noi(p.x*.018f,p.z*.016f+.6f)-.5f)/(1+fx*11.f+fz*11.f);
     f detail=1-ss(.005f,.062f,fx+.36f*fz);
     f blade=detail>0?(noi(p.x*.075f+p.z*.009f,p.z*.033f+.35f)-.5f)*detail:0;
     f stripe=sinf((p.z+.067f*patch+.025f*brush)*(3.14159f/5.5f));
     f edge=.044f+.32f*fz;
     f band=ss(-edge,edge,stripe);
     f cross=ss(-.045f-.30f*fx,.045f+.30f*fx,
                sinf((p.x+.05f*patch)*(3.14159f/6.8f)));
     f seam=(1-ss(0,.036f+.66f*fz,fabsf(stripe)))/(1+8*fz);
     f fib=.35f*turf+.69f*blade;
     f light=fmaxf(.25f,.704f+.395f*band+.155f*cross+.26f*patch+.25f*brush+.105f*seam+fib);
     f tint=.009f*patch+.004f*brush;
     v3 al=mul(V(.012f+tint+.007f*band,.088f+.004f*band,.028f-.7f*tint),light);
     /* Frayed grass close to the goal and spot, without painting on the line. */
     if(p.z<13.f&&fabsf(p.x)<8.f){
       f goal=p.x*p.x*.020f+(p.z-1.8f)*(p.z-1.8f)*.074f;
       f spot=p.x*p.x*.28f+(p.z-11.f)*(p.z-11.f)*.58f;
       f wear=(1-ss(.02f,1.f,fminf(goal,spot)))*cl(.225f+.66f*patch+1.f*turf+.62f*blade,0,.75f);
       al=add(mul(al,1-wear),mul(V(.082f,.085f,.029f),wear));
     }
     if(fabsf(p.x)>34.8f||p.z<-.8f)al=mul(al,.66f);
     v3 n=nrm(V(.31f*turf+.60f*blade,1,.17f*brush-.40f*blade+.046f*(band-.5f)));
     f lw=cl(lines(p.x,p.z,fx,fz)*(.83f+.51f*fib),0,1);
     al=add(mul(al,1-lw),mul(V(.75f,.78f,.73f),lw));
     f hk[4]={0,0,0,0};f ao=1;for(int q=0;q<S->ni;q++){f dx=p.x-I[q].pos[0],dz=p.z-I[q].pos[2],R=.42f*I[q].scale;if(I[q].halka>0){f rr=hypotf(dx,dz)-.40f*I[q].scale,fw=fmaxf(fx,fz);f A=I[q].halka*cl((.055f+fw*.5f-fabsf(rr))/fw,0,1)*cl(.11f/fw,0,1);A=fmaxf(A,I[q].halka*.22f*(rr<0?1:0));hk[3]=hk[3]*(1-A)+A;for(int k=0;k<3;k++)hk[k]=hk[k]*(1-A)+I[q].pal[6][k]*A;R=.16f*I[q].scale;}f d2=dx*dx+dz*dz;
       if(d2<4.f&&I[q].pos[1]<1){
         /* The broad contact patch has no flat, black disk under a runner. */
         f w=.42f+R*R;
         ao*=1-.54f*expf(-d2/w)*(1-cl(I[q].pos[1],0,1));
       }
     }
     if(br>0){f e=hypotf(p.x-bc.x,p.z-bc.z),hh=bc.y-br;ao*=1-.65f*expf(-e*e/(br*br)*1.6f)*cl(1-hh/(3*br),0,1);}
     if(on){
       /* Matte turf catches a narrow layer of cool reflected light. Keep
          the larger pools of warm and cool light fixed to the floodlights. */
       c=shade(p,n,v,al,.94f,0,ao,.0f,.019f);
       f X=p.x-.21f*(p.z-18.f),Z=p.z-21.f;
       f spread=1-ss(0,1,X*X*.00175f+Z*Z*.00275f);
       f sun=.835f+.37f*spread-.22f*ss(22.f,37.f,fabsf(p.x))
             -.13f*(1-ss(-2.f,6.f,p.z));
       f warm=ss(-10.f,19.f,p.x-.24f*Z);
       c.x*=.85f+.18f*warm; c.z*=1.07f-.18f*warm;
       c=mul(c,sun*(.73f+.27f*ao));
     }else{c=shade(p,V(0,1,0),v,V(.030f,.036f,.042f),.9f,0,1,0,.045f);c=mul(c,.45f);}
     if(p.z<3.5f&&p.z>-3&&fabsf(p.x)<37.5f){f k=expf(-(p.z+3)*.8f)*.22f;c.x+=k*.2f*al.x*4;c.y+=k*al.y*3;c.z+=k*.5f*al.z*5;}
     if(hk[3]>0){f l=.35f+.65f*ao;c=V(c.x*(1-hk[3])+hk[0]*1.25f*l,c.y*(1-hk[3])+hk[1]*1.25f*l,c.z*(1-hk[3])+hk[2]*1.25f*l);}
     /* zemine isikla cizim */
     f gu=(p.x-S->gl[0])/(S->gl[2]-S->gl[0]),gv=(p.z-S->gl[1])/(S->gl[3]-S->gl[1]);if(gu>0&&gu<1&&gv>0&&gv<1){f X=gu*(S->gw-1),Y=gv*(S->gh-1);int i=X,j=Y;f a=X-i,b=Y-j;if(i>S->gw-2)i=S->gw-2;if(j>S->gh-2)j=S->gh-2;uint8_t*q=gt+((size_t)j*S->gw+i)*4;int rw=S->gw*4;f e[4];for(int k=0;k<4;k++)e[k]=((q[k]*(1-a)+q[4+k]*a)*(1-b)+(q[rw+k]*(1-a)+q[rw+4+k]*a)*b)/255.f;
       f A=e[3]*cl(.92f+fib*.3f,0,1);f lum=ao*.4f+.6f;c.x=c.x*(1-A)+e[0]*e[0]*1.7f*A*lum;c.y=c.y*(1-A)+e[1]*e[1]*1.7f*A*lum;c.z=c.z*(1-A)+e[2]*e[2]*1.7f*A*lum;}}
   else if(kind==7){if(st_==1)c=tribun(eye,d,best,sq_,se_,sa_,sv_,1.f/fl*2.f,S->bordt/.012f,S->cosku);
     else if(st_==3){
       /* Cantilever ribs, cross braces and twin banks of white match lights. */
       f x0=fabsf(remainderf(sa_,6.5f)),y0=fabsf(remainderf(sv_,4.2f));
       f rib=1-ss(.085f,.17f,fminf(x0,fminf(y0,fabsf(x0-.78f*y0))));
       c=mul(V(.019f,.031f,.057f),.67f+1.64f*rib);
       if(sv_<3.2f&&fabsf(remainderf(sa_,13.f))<4.8f){
         f x1=remainderf(sa_,.78f),y1=remainderf(sv_-.55f,1.10f);
         f lit=1-ss(.23f,.37f,sqrtf(x1*x1+.77f*y1*y1));
         c=add(c,mul(V(.77f,.91f,1.f),.43f+8.9f*lit));
       }
     }
     else if(st_==4){
       f line=1-ss(.023f,.072f,fabsf(fabsf(sv_-.5f)-.34f));
       c=add(V(.009f,.024f,.051f),mul(V(.10f,1.36f,1.53f),line));
     }
     else if(st_==2){
       f U=sa_/74.f-S->bordt*.75f;U-=floorf(U);
       if(sv_>.17f&&sv_<.70f){
         int i=U*(BW-1),j=cl(1-(sv_-.17f)/.53f,0,1)*(BH-1);
         uint8_t*q=bord+(j*BW+i)*3;
         c=V(q[0]*q[0]/65025.f+.003f,q[1]*q[1]/65025.f+.004f,q[2]*q[2]/65025.f+.009f);
       }else {
         f zone=1-ss(.023f,.052f,fabsf(fabsf(sv_-.45f)-.34f));
         f prog=.65f+.32f*cosf(sa_*.28f+S->bordt*86);
         c=add(V(.006f,.013f,.033f),mul(V(.035f,.64f,.76f),zone*prog));
       }
     }
     else c=V(.018f,.022f,.03f);}
   else if(kind==4){c=shade(p,hn,v,V(.88f,.89f,.9f),.3f,0,.6f+.4f*cl(p.y,0,1),1,.045f);}
   else if(kind==5){f U=hu+S->bordt;U-=floorf(U);f X=U*(BW-1),Y=hv*(BH-1);int i=X,j=Y;if(j>BH-2)j=BH-2;if(i>BW-2)i=BW-2;f a=X-i,b=Y-j;uint8_t*q=bord+(j*BW+i)*3;f e[3];for(int k=0;k<3;k++){e[k]=((q[k]*(1-a)+q[3+k]*a)*(1-b)+(q[BW*3+k]*(1-a)+q[BW*3+3+k]*a)*b)/255.f;e[k]=e[k]*e[k]*1.15f+.004f;}c=V(e[0],e[1],e[2]);}
   else c=V(.012f,.014f,.02f);
   /* file */
   if(kind!=0||1){f hx=6,hy=4.4f,dp=2.6f;for(int q=0;q<4;q++){f t=-1,a=0,b=0;v3 pp;if(q==0){t=(-dp-eye.z)/d.z; if(t>0){pp=add(eye,mul(d,t));f bg=S->nett*expf(-((pp.x-S->netk[0])*(pp.x-S->netk[0])+(pp.y-S->netk[1])*(pp.y-S->netk[1]))*.5f);t=(-dp-bg-eye.z)/d.z;pp=add(eye,mul(d,t));if(fabsf(pp.x)>hx||pp.y<0||pp.y>hy*.93f)t=-1;a=pp.x+.21f;b=pp.y;}}
      else if(q<3){f X=q==1?-hx:hx;t=(X-eye.x)/d.x;if(t>0){pp=add(eye,mul(d,t));if(pp.z>0||pp.z<-dp||pp.y<0||pp.y>hy*.96f)t=-1;a=pp.z;b=pp.y;}}
      else{t=(hy*.95f-eye.y)/d.y;if(t>0){pp=add(eye,mul(d,t));if(pp.z>0||pp.z<-dp||fabsf(pp.x)>hx)t=-1;a=pp.x+.21f;b=pp.z;}}
      if(t>0&&t<best){f A=netpat(a,b,t/fl*2.6f)*.79f;f lm=.82f;c=V(c.x*(1-A)+lm*A,c.y*(1-A)+lm*A,c.z*(1-A)+lm*A);}}}
   if(kind&&zz<139){f fg=1-expf(-best*.0018f);c=V(c.x*(1-fg)+.035f*fg,c.y*(1-fg)+.060f*fg,c.z*(1-fg)+.085f*fg);}
   acc[0]+=fminf(c.x,9)/ns;acc[1]+=fminf(c.y,9)/ns;acc[2]+=fminf(c.z,9)/ns;zacc+=(1/zz)/ns;}
  size_t o=(size_t)y*W+x;col[o*3]=acc[0];col[o*3+1]=acc[1];col[o*3+2]=acc[2];dep[o]=1/zacc;}
 /* temas golgesi: karsilikli derinlik ciftleri icbukeyse karart */
 {static f*ao=0,*ab;static int aow=0;int aw=W/2,ah=H/2;if(aow!=aw){aow=aw;ao=malloc(sizeof(f)*aw*ah);ab=malloc(sizeof(f)*aw*ah);}
  for(int y=0;y<ah;y++)for(int x=0;x<aw;x++){f z=dep[(size_t)(2*y)*W+2*x];ao[y*aw+x]=1;if(z>46)continue;f R0=.62f*fl*.5f/z;if(R0<2.5f)continue;if(R0>70)R0=70;f i0=1/z,oc=0;f an=((x*13+y*37)&15)*.19635f;
   for(int q=0;q<6;q++){f g=an+q*.5236f,R=R0*(.22f+.78f*((q*5+((x+y*3)&3))%6)/5.f);int dx=cosf(g)*R,dy=sinf(g)*R;int X1=2*x+dx,Y1=2*y+dy,X2=2*x-dx,Y2=2*y-dy;if(X1<0||X2<0||X1>=W||X2>=W||Y1<0||Y2<0||Y1>=H||Y2>=H)continue;f a=1/dep[(size_t)Y1*W+X1]-i0,b=1/dep[(size_t)Y2*W+X2]-i0;f lm=.50f*i0*i0;if(a>lm)a=lm*fmaxf(0,2-a/lm);if(b>lm)b=lm*fmaxf(0,2-b/lm);if(a<-lm||b<-lm)continue;oc+=cl((a+b)*z*z/.62f*1.5f-.03f,0,1);}
   ao[y*aw+x]=1-.50f*cl(oc/6*1.7f,0,1);}
  for(int y=0;y<ah;y++)for(int x=0;x<aw;x++){f zc=dep[(size_t)(2*y)*W+2*x],s=0,w=0;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){int X=x+i,Y=y+j;if(X<0||Y<0||X>=aw||Y>=ah)continue;f k=fabsf(dep[(size_t)(2*Y)*W+2*X]-zc)<.35f?1:.02f;s+=k*ao[Y*aw+X];w+=k;}ab[y*aw+x]=s/w;}
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){f k=ab[(y/2)*aw+x/2];size_t o=((size_t)y*W+x)*3;col[o]*=k;col[o+1]*=k;col[o+2]*=k;}}
 /* alan derinligi: yari cozunurluk */
 int hw=W/2,hh=H/2;static f*hc=0,*ho,*hcoc;if(!hc){hc=malloc(sizeof(f)*3*hw*hh);ho=malloc(sizeof(f)*3*hw*hh);hcoc=malloc(sizeof(f)*hw*hh);}
 f K=S->apert*H*.5f; 
 #define COC(z) cl(K*fabsf(1/(z)-1/S->focus),0,26)
 for(int y=0;y<hh;y++)for(int x=0;x<hw;x++){f m=0,s[3]={0,0,0};for(int q=0;q<4;q++){size_t o=(size_t)(2*y+(q>>1))*W+2*x+(q&1);for(int k=0;k<3;k++)s[k]+=col[o*3+k]*.25f;m+=COC(dep[o])*.25f*(dep[o]<S->focus?-1:1);}for(int k=0;k<3;k++)hc[(y*hw+x)*3+k]=s[k];hcoc[y*hw+x]=m*.5f;}
 f gx[40],gy[40];for(int i=0;i<40;i++){f R=sqrtf((i+.5f)/40),a=i*2.399963f;gx[i]=R*cosf(a);gy[i]=R*sinf(a);}
 for(int y=0;y<hh;y++)for(int x=0;x<hw;x++){int o=y*hw+x;f cc=hcoc[o],R=fabsf(cc);
   for(int q=0;q<8;q++){int X=cl(x+gx[q*5+3]*13,0,hw-1),Y=cl(y+gy[q*5+3]*13,0,hh-1);f e=-hcoc[Y*hw+X];if(e>R&&e>hypotf(X-x,Y-y))R=e;}
   if(R<.45f){for(int k=0;k<3;k++)ho[o*3+k]=hc[o*3+k];continue;}
   f s[3]={hc[o*3],hc[o*3+1],hc[o*3+2]},wt=1;for(int i=0;i<40;i++){int X=x+gx[i]*R+.5f,Y=y+gy[i]*R+.5f;if(X<0||Y<0||X>=hw||Y>=hh)continue;f e=hcoc[Y*hw+X],ae=fabsf(e),dd=sqrtf((i+.5f)/40)*R;if(e>cc&&cc>0){ae=fminf(ae,cc*1.5f);}f ww=cl(ae-dd+1,0,1);for(int k=0;k<3;k++)s[k]+=hc[(Y*hw+X)*3+k]*ww;wt+=ww;}
   for(int k=0;k<3;k++)ho[o*3+k]=s[k]/wt;hc[o*3]=hc[o*3];}
 /* parlama: 1/8 */
 int qw=W/8,qh=H/8;static f*b0=0,*b1;if(!b0){b0=malloc(sizeof(f)*3*qw*qh);b1=malloc(sizeof(f)*3*qw*qh);}
 for(int y=0;y<qh;y++)for(int x=0;x<qw;x++)for(int k=0;k<3;k++){f s=0;for(int j=0;j<4;j++)for(int i=0;i<4;i++)s+=fmaxf(ho[((y*4+j)*hw+x*4+i)*3+k]-.85f,0);b0[(y*qw+x)*3+k]=s/16;}
 for(int ps=0;ps<3;ps++){int R=ps==0?3:ps==1?7:12;for(int y=0;y<qh;y++)for(int k=0;k<3;k++){f s=0;for(int i=-R;i<=R;i++)s+=b0[(y*qw+(int)cl(i,0,qw-1))*3+k];for(int x=0;x<qw;x++){b1[(y*qw+x)*3+k]=s/(2*R+1);s+=b0[(y*qw+(int)cl(x+R+1,0,qw-1))*3+k]-b0[(y*qw+(int)cl(x-R,0,qw-1))*3+k];}}
  for(int x=0;x<qw;x++)for(int k=0;k<3;k++){f s=0;for(int i=-R;i<=R;i++)s+=b1[((int)cl(i,0,qh-1)*qw+x)*3+k];for(int y=0;y<qh;y++){b0[(y*qw+x)*3+k]=s/(2*R+1);s+=b1[((int)cl(y+R+1,0,qh-1)*qw+x)*3+k]-b1[((int)cl(y-R,0,qh-1)*qw+x)*3+k];}}}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){size_t o=(size_t)y*W+x;f X=cl((x-.5f)*.5f,0,hw-1.001f),Y=cl((y-.5f)*.5f,0,hh-1.001f);int i=X,j=Y;f a=X-i,b=Y-j;int i1=i+1<hw?i+1:i,j1=j+1<hh?j+1:j;
   f cc=COC(dep[o]),nb=0;{f e=-hcoc[j*hw+i];int st=6;for(int q=0;q<8;q++){int XX=cl(i+gx[q*5+3]*st*2,0,hw-1),YY=cl(j+gy[q*5+3]*st*2,0,hh-1);f z=-hcoc[YY*hw+XX];if(z>hypotf(XX-i,YY-j)&&z>e)e=z;}nb=cl(e*1.2f-.8f,0,1);}
   f m=fmaxf(ss(.7f,2.2f,cc),nb);f QX=cl((x-3.5f)/8,0,qw-1.001f),QY=cl((y-3.5f)/8,0,qh-1.001f);int qi=QX,qj=QY;f qa=QX-qi,qb=QY-qj;int qi1=qi+1<qw?qi+1:qi,qj1=qj+1<qh?qj+1:qj;
   f vx=(x-W*.5f)/W,vy=(y-H*.5f)/H,vg=1-.19f*ss(.28f,.86f,sqrtf(vx*vx*1.2f+vy*vy));f oo[3];
   for(int k=0;k<3;k++){f B=(ho[(j*hw+i)*3+k]*(1-a)+ho[(j*hw+i1)*3+k]*a)*(1-b)+(ho[(j1*hw+i)*3+k]*(1-a)+ho[(j1*hw+i1)*3+k]*a)*b;f G_=(b0[(qj*qw+qi)*3+k]*(1-qa)+b0[(qj*qw+qi1)*3+k]*qa)*(1-qb)+(b0[(qj1*qw+qi)*3+k]*(1-qa)+b0[(qj1*qw+qi1)*3+k]*qa)*qb;
     f c=(col[o*3+k]*(1-m)+B*m+G_*.30f)*S->exposure*vg;c=c*(2.51f*c+.03f)/(c*(2.43f*c+.59f)+.14f);oo[k]=powf(cl(c,0,1),1/2.2f);}
   f l=oo[0]*.3f+oo[1]*.59f+oo[2]*.11f;for(int k=0;k<3;k++)out[o*3+k]=(uint8_t)cl((l+(oo[k]-l)*S->sat)*S->fade*255+.5f+(((x*7+y*13+k*5)&3)-1.5f)*.3f,0,255);}
 return 0;}
