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
#define MM 24
#define MI 40
typedef struct{int nv,nt;f*v,*n,*p,*a;int*t;}Mesh; static Mesh ME[MM];
typedef struct{int mesh,num; f M[9],pos[3],scale,pal[9][3]; f glow[3]; f mat;}Inst;
static f *noise;static int NS=1024; static f*pano;static int PW,PH; static uint8_t*nums; static int NW,NH; static uint8_t*bord;static int BW,BH;
void set_mesh(int i,int nv,int nt,f*v,f*n,f*p,f*a,int*t){Mesh m={nv,nt,v,n,p,a,t};ME[i]=m;}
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
static f shadow(int k,v3 p,f bias,int sx,int sy){Lt*l=&L[k];v3 q=sub(p,l->c);f x=(dot(q,l->r)/l->ext*.5f+.5f)*SM,y=(dot(q,l->u)/l->ext*.5f+.5f)*SM,z=dot(q,l->d)-bias;
 if(x<6||y<6||x>SM-7||y>SM-7)return 1;static const f PD[12][2]={{-.33,-.41},{-.84,-.07},{-.7,.46},{-.2,.62},{.96,-.19},{.47,-.48},{.52,.77},{.19,-.89},{.51,.06},{.9,.41},{-.32,-.93},{-.79,-.6}};
 f an=((sx*73856093u^sy*19349663u)&255)*.0245f,ca=cosf(an),sa=sinf(an);f o=0;f R=.10f/l->ext*.5f*SM; {static const int Q[4]={1,4,6,7};int h=0;for(int j=0;j<4;j++){int i=Q[j];f a=(PD[i][0]*ca-PD[i][1]*sa)*R*1.25f,b=(PD[i][0]*sa+PD[i][1]*ca)*R*1.25f;h+=smap[k][(int)(y+b)*SM+(int)(x+a)]>z;}if(h==0)return 0;if(h==4)return 1;} for(int i=0;i<12;i++){f a=(PD[i][0]*ca-PD[i][1]*sa)*R,b=(PD[i][0]*sa+PD[i][1]*ca)*R;o+=smap[k][(int)(y+b)*SM+(int)(x+a)]>z;}return o/12;}
static f ggx(f nh,f a){f a2=a*a,d=nh*nh*(a2-1)+1;return a2/(3.14159f*d*d+1e-6f);}
static const v3 LC[2]={{3.3f,3.05f,2.7f},{.95f,1.25f,1.75f}};
static v3 IC[12];
static v3 shade(v3 p,v3 n,v3 v,v3 alb,f rough,f metal,f ao,f coat,int sx,int sy){
 v3 o; f up=n.y*.5f+.5f; v3 amb=V(.07f+.11f*up,.10f+.14f*up,.10f+.23f*up); o=V(alb.x*amb.x*ao*(1-metal),alb.y*amb.y*ao*(1-metal),alb.z*amb.z*ao*(1-metal));
 f nv=cl(dot(n,v),0,1),fr=powf(1-nv,5);
 for(int k=0;k<2;k++){v3 l=mul(L[k].d,-1);f nl=dot(n,l);if(nl<=0)continue;f s=shadow(k,add(p,mul(n,.07f)),.07f,sx,sy);if(s<=0)continue;v3 h=nrm(add(l,v));f nh=cl(dot(n,h),0,1);
  f sp=ggx(nh,rough*rough)*.045f*nl*(1-metal); f sc=coat*ggx(nh,.02f)*.012f*nl; f me=metal*ggx(nh,rough*rough)*.25f*nl; f a=ao*.4f+.6f;
  o.x+=s*a*LC[k].x*(alb.x*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.x);o.y+=s*a*LC[k].y*(alb.y*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.y);o.z+=s*a*LC[k].z*(alb.z*nl*.62f*(1-metal)+cl(sp+sc,0,3)+me*alb.z);}
 if(coat<=0&&metal<=0)return o;
 v3 rf=sub(mul(n,2*dot(n,v)),v);v3 e=env(rf,1);if(rf.y<0){f g=cl(-rf.y*3,0,1);e=V(e.x*(1-g)+.02f*g,e.y*(1-g)+.06f*g,e.z*(1-g)+.02f*g);}
 f F=(.035f+.55f*fr)*coat*ao; o.x+=e.x*(F*(1-metal)+metal*alb.x*ao);o.y+=e.y*(F*(1-metal)+metal*alb.y*ao);o.z+=e.z*(F*(1-metal)+metal*alb.z*ao);
 if(coat>0){o.x+=fr*.12f*ao;o.y+=fr*.15f*ao;o.z+=fr*.2f*ao;} return o;}
/* cizgiler */
static f seg(f x,f c,f hw,f fw){return cl((hw+fw*.5f-fabsf(x-c))/fw,0,1)*cl(2*hw/fw,0,1);}
static f lines(f x,f z,f fx,f fz){f hw=.13f,o=0;f ax=fabsf(x);
 #define UU(e) o=fmaxf(o,e)
 f inx=ax<34.13f;f inz=z>-.13f&&z<104.f;
 if(inx){UU(seg(z,0,hw,fz));UU(seg(z,52,hw,fz));} if(inz)UU(seg(ax,34,hw,fx));
 if(ax<20.13f)UU(seg(z,16.5f,hw,fz)); if(z>0&&z<16.6f)UU(seg(ax,20,hw,fx)); if(ax<11.13f)UU(seg(z,6,hw,fz)); if(z>0&&z<6.1f)UU(seg(ax,11,hw,fx));
 f fw=fmaxf(fx,fz); f d=hypotf(x,z-11); if(z>16.5f)UU(seg(d,9.15f,hw,fw)); UU(cl((.28f+fw*.5f-d)/fw,0,1)); d=hypotf(x,z-52);UU(seg(d,9.15f,hw,fw));UU(cl((.28f+fw*.5f-d)/fw,0,1)); return o;}
typedef struct{f eye[3],tgt[3],fov,focus,apert,roll,exposure,sat; f gl[4]; int gw,gh; f ball[3],ballR[9],ballr; f netk[3],nett; int ni; f lc[3],lext; f bordt; f fade;}Sc;
static f *col,*dep;static int CW,CH;static G*gb;
static inline f netpat(f u,f w,f fw){f s=.42f;f a=fabsf(u/s-roundf(u/s))*s,b=fabsf(w/s-roundf(w/s))*s;f hw=.016f;f k=cl(2*hw/fw,0,1);return fmaxf(cl((hw+fw*.5f-a)/fw,0,1),cl((hw+fw*.5f-b)/fw,0,1))*k;}
int render(Sc*S,Inst*I,uint8_t*gt,uint8_t*out,int W,int H){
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
    f ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(k==2&&ar>=0)continue;if(fabsf(ar)<1e-9f)continue;
    f x0=fminf(a[0],fminf(b[0],c[0])),x1=fmaxf(a[0],fmaxf(b[0],c[0])),y0=fminf(a[1],fminf(b[1],c[1])),y1=fmaxf(a[1],fmaxf(b[1],c[1]));
    if(x1<0||y1<0||x0>=sw||y0>=sh)continue;int X0=(int)ceilf(fmaxf(x0-.5f,0)),X1=(int)fminf(x1-.5f,sw-1),Y0=(int)ceilf(fmaxf(y0-.5f,0)),Y1=(int)fminf(y1-.5f,sh-1);f ia=1/ar;
    for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){f px=x+.5f,py=y+.5f;f e1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))*ia,e2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))*ia;if(e1<0||e2<0||e1+e2>1)continue;
      if(k<2){f z=a[2]+(b[2]-a[2])*e1+(c[2]-a[2])*e2;f*s=&smap[k][y*SM+x];if(z<*s)*s=z;}
      else{f i0=(1-e1-e2)/a[2],i1=e1/b[2],i2=e2/c[2],z=1/(i0+i1+i2);G*g=&gb[(size_t)y*w+x];if(z<g->z){g->z=z;g->u=i1*z;g->v=i2*z;g->tri=t;g->inst=q;}}}}}}
 v3 bc=V(S->ball[0],S->ball[1],S->ball[2]);f br=S->ballr;
 for(int k=0;k<2;k++)if(br>0){v3 d=sub(bc,L[k].c);f cx=(dot(d,L[k].r)/L[k].ext*.5f+.5f)*SM,cy=(dot(d,L[k].u)/L[k].ext*.5f+.5f)*SM,z=dot(d,L[k].d),R=br/L[k].ext*.5f*SM;
  for(int y=cy-R;y<=cy+R;y++)for(int x=cx-R;x<=cx+R;x++)if(x>=0&&y>=0&&x<SM&&y<SM){f a=x-cx,b=y-cy,e=1-(a*a+b*b)/(R*R);if(e>0){f*s=&smap[k][y*SM+x];f q=z-br*sqrtf(e);if(q<*s)*s=q;}}}
 /* diregi golgelere kat */
 v3 PA[3]={{-6,0,0},{6,0,0},{-6,4.4f,0}},PB[3]={{-6,4.4f,0},{6,4.4f,0},{6,4.4f,0}};
 for(int k=0;k<2;k++)for(int s=0;s<3;s++)for(int i=0;i<1200;i++){v3 p=add(PA[s],mul(sub(PB[s],PA[s]),i/1199.f));v3 d=sub(p,L[k].c);int x=(dot(d,L[k].r)/L[k].ext*.5f+.5f)*SM,y=(dot(d,L[k].u)/L[k].ext*.5f+.5f)*SM;f z=dot(d,L[k].d);int R=.12f/L[k].ext*.5f*SM+1;for(int b=-R;b<=R;b++)for(int a=-R;a<=R;a++)if(x+a>=0&&y+b>=0&&x+a<SM&&y+b<SM){f*q=&smap[k][(y+b)*SM+x+a];if(z<*q)*q=z;}}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  G*g4[4]={&gb[(size_t)(2*y)*w+2*x],&gb[(size_t)(2*y)*w+2*x+1],&gb[(size_t)(2*y+1)*w+2*x],&gb[(size_t)(2*y+1)*w+2*x+1]};
  int same=1;for(int s=1;s<4;s++)if(g4[s]->inst!=g4[0]->inst||fabsf(g4[s]->z-g4[0]->z)>.02f*g4[0]->z)same=0;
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
   if(d.z<0){f t=(-3.0f-eye.z)/d.z;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&fabsf(p.x)<37.5f){best=t;kind=5;hn=V(0,0,1);hu=(p.x+37.5f)/18.f;hv=1-p.y/1.15f;}}
   else {f t=(-3.0f-eye.z)/d.z;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&fabsf(p.x)<37.5f){best=t;kind=6;}}
   {f X=d.x>0?37.5f:-37.5f;f t=(X-eye.x)/d.x;v3 p=add(eye,mul(d,t));if(t>0&&t<best&&p.y>0&&p.y<1.15f&&p.z>-3&&p.z<108){best=t;kind=5;hn=V(d.x>0?-1:1,0,0);hu=(d.x>0?p.z:108-p.z)/18.f;hv=1-p.y/1.15f;}}
   v3 p=add(eye,mul(d,best)),v=mul(d,-1),c;f zz=best;
   if(kind==0){c=env(d,0);zz=140;}
   else if(kind==1){Inst*T=&I[g->inst];Mesh*m=&ME[T->mesh];int*t=m->t+g->tri*3;f b1,b2;if(same){b1=.5f*(g4[0]->u+g4[3]->u);b2=.5f*(g4[0]->v+g4[3]->v);if(g4[0]->tri!=g4[3]->tri){b1=g->u;b2=g->v;}}else{b1=g->u;b2=g->v;}f b0=1-b1-b2;
     f ln[3],lpz[3];for(int q=0;q<3;q++){ln[q]=m->n[t[0]*3+q]*b0+m->n[t[1]*3+q]*b1+m->n[t[2]*3+q]*b2;lpz[q]=m->v[t[0]*3+q]*b0+m->v[t[1]*3+q]*b1+m->v[t[2]*3+q]*b2;}
     v3 n=nrm(xn(T,ln));f ao=m->a[t[0]]*b0+m->a[t[1]]*b1+m->a[t[2]]*b2;int pt=(int)m->p[t[0]];f*pc=T->pal[pt];v3 al=V(pc[0],pc[1],pc[2]);
     f ro=pt==0?.55f:pt==1?.6f:pt==2||pt==3?.5f:.35f,me=0,co=pt==6?1.f:pt==5?.9f:.55f;
     if(T->mat>0){me=T->mat;ro=.28f;co=1;}
     if(pt==2&&T->num>=0&&ln[2]<-.12f){f uu=.5f-lpz[0]/.27f*-1.f,vv=(1.53f-lpz[1])/.31f;uu=1-uu;uu=1-uu;uu=.5f-lpz[0]/.27f;if(uu>0&&uu<1&&vv>0&&vv<1){int i=uu*(NW-1),j=vv*(NH-1);f k=nums[T->num*NW*NH+j*NW+i]/255.f;al=V(al.x*(1-k)+T->pal[8][0]*k,al.y*(1-k)+T->pal[8][1]*k,al.z*(1-k)+T->pal[8][2]*k);}}
     if(T->mat>0&&T->num>=100){f uu=lpz[0]*.5f+.5f,vv=.5f-lpz[1]*.5f;int i=cl(uu,0,1)*(BW>0?511:0),j=cl(vv,0,1)*511;(void)i;(void)j;}
     c=shade(p,n,v,al,ro,me,ao,co,x,y);c=add(c,pt==6?V(T->glow[0],T->glow[1],T->glow[2]):V(0,0,0));}
   else if(kind==2){v3 n=nrm(sub(p,bc));f*R=S->ballR;v3 q=V(R[0]*n.x+R[3]*n.y+R[6]*n.z,R[1]*n.x+R[4]*n.y+R[7]*n.z,R[2]*n.x+R[5]*n.y+R[8]*n.z);f m1=-1,m2=-1;for(int i=0;i<12;i++){f k=dot(q,IC[i]);if(k>m1){m2=m1;m1=k;}else if(k>m2)m2=k;}
     f fwp=best/fl*2/br;f ang=acosf(cl(m1,-1,1));f k=1-ss(.36f-fwp,.36f+fwp,ang);f sm=1-ss(.012f,.02f+fwp,fabsf(m1-m2)*.6f)*1.f;sm*=(ang>.36f)?.55f:0;v3 al=V(.86f*(1-k)+.02f*k,.87f*(1-k)+.025f*k,.88f*(1-k)+.035f*k);al=mul(al,1-sm*.6f);
     c=shade(p,n,v,al,.38f,0,.35f+.65f*cl(n.y*.7f+.65f,0,1),.9f,x,y);}
   else if(kind==3){f t=best;f fwx=t/fl*2.0f,fwz=fwx/fmaxf(-d.y,.03f);if(fwz>4)fwz=4;f ca=fabsf(d.x),cz=fabsf(d.z),cs=ca+cz+1e-6f;f fx=fwx+(fwz-fwx)*(ca/cs),fz=fwx+(fwz-fwx)*(cz/cs);
     int on=fabsf(p.x)<37.5f&&p.z>-3;v3 al;f str=ss(-.04f,.04f,sinf(p.z*3.14159f/5.5f)*.5f);f fade=1/(1+fwz*9);
     f n1=noi(p.x*.061f,p.z*.061f)-.5f,n2=noi(p.x*.37f+.3f,p.z*.37f)-.5f,n3=noi(p.x*.91f,p.z*.91f+.7f)-.5f;f fib=(n2*.55f+n3*.75f)*fade;
     f br_=.80f+.24f*str+n1*.18f+fib*1.05f;al=V(.022f*br_,.118f*br_,.034f*br_);if(p.x*p.x>34.8f*34.8f||p.z<-.8f)al=mul(al,.62f);
     v3 n=nrm(V(fib*.9f,1,(n3-n2)*.9f*fade));f ln=lines(p.x,p.z,fx,fz);f lw=ln*(.86f+fib*.8f);al=V(al.x*(1-lw)+.80f*lw,al.y*(1-lw)+.83f*lw,al.z*(1-lw)+.80f*lw);
     f ao=1;for(int q=0;q<S->ni;q++){f dx=p.x-I[q].pos[0],dz=p.z-I[q].pos[2],R=.42f*I[q].scale;f e=hypotf(dx,dz)-R;if(e<1.2f&&I[q].pos[1]<1){f k=.62f*expf(-fmaxf(e,0)*3.2f)*(1-cl(I[q].pos[1],0,1));ao*=1-k;}}
     if(br>0){f e=hypotf(p.x-bc.x,p.z-bc.z),hh=bc.y-br;ao*=1-.65f*expf(-e*e/(br*br)*1.6f)*cl(1-hh/(3*br),0,1);}
     if(on){c=shade(p,n,v,al,.85f,0,ao,.0f,x,y);f sp=hypotf(p.x-S->lc[0],p.z-S->lc[2]);f k=.22f+.80f*(1-ss(3.f,30.f,sp));c=mul(c,k);}else c=V(.004f,.005f,.008f);
     if(p.z<3.5f&&p.z>-3&&fabsf(p.x)<37.5f){f k=expf(-(p.z+3)*.8f)*.22f;c.x+=k*.2f*al.x*4;c.y+=k*al.y*3;c.z+=k*.5f*al.z*5;}
     /* zemine isikla cizim */
     f gu=(p.x-S->gl[0])/(S->gl[2]-S->gl[0]),gv=(p.z-S->gl[1])/(S->gl[3]-S->gl[1]);if(gu>0&&gu<1&&gv>0&&gv<1){f X=gu*(S->gw-1),Y=gv*(S->gh-1);int i=X,j=Y;f a=X-i,b=Y-j;if(i>S->gw-2)i=S->gw-2;if(j>S->gh-2)j=S->gh-2;uint8_t*q=gt+((size_t)j*S->gw+i)*4;int rw=S->gw*4;f e[4];for(int k=0;k<4;k++)e[k]=((q[k]*(1-a)+q[4+k]*a)*(1-b)+(q[rw+k]*(1-a)+q[rw+4+k]*a)*b)/255.f;
       f A=e[3]*(.92f+fib*.6f);f lum=ao*.4f+.6f;c.x=c.x*(1-A)+e[0]*e[0]*1.7f*A*lum;c.y=c.y*(1-A)+e[1]*e[1]*1.7f*A*lum;c.z=c.z*(1-A)+e[2]*e[2]*1.7f*A*lum;}}
   else if(kind==4){c=shade(p,hn,v,V(.88f,.89f,.9f),.3f,0,.6f+.4f*cl(p.y,0,1),1,x,y);}
   else if(kind==5){f U=hu+S->bordt;U-=floorf(U);f X=U*(BW-1),Y=hv*(BH-1);int i=X,j=Y;if(j>BH-2)j=BH-2;if(i>BW-2)i=BW-2;f a=X-i,b=Y-j;uint8_t*q=bord+(j*BW+i)*3;f e[3];for(int k=0;k<3;k++){e[k]=((q[k]*(1-a)+q[3+k]*a)*(1-b)+(q[BW*3+k]*(1-a)+q[BW*3+3+k]*a)*b)/255.f;e[k]=e[k]*e[k]*1.15f+.004f;}c=V(e[0],e[1],e[2]);}
   else c=V(.012f,.014f,.02f);
   /* file */
   if(kind!=0||1){f hx=6,hy=4.4f,dp=2.6f;for(int q=0;q<4;q++){f t=-1,a=0,b=0;v3 pp;if(q==0){t=(-dp-eye.z)/d.z; if(t>0){pp=add(eye,mul(d,t));f bg=S->nett*expf(-((pp.x-S->netk[0])*(pp.x-S->netk[0])+(pp.y-S->netk[1])*(pp.y-S->netk[1]))*.5f);t=(-dp-bg-eye.z)/d.z;pp=add(eye,mul(d,t));if(fabsf(pp.x)>hx||pp.y<0||pp.y>hy*.93f)t=-1;a=pp.x+.21f;b=pp.y;}}
      else if(q<3){f X=q==1?-hx:hx;t=(X-eye.x)/d.x;if(t>0){pp=add(eye,mul(d,t));if(pp.z>0||pp.z<-dp||pp.y<0||pp.y>hy*.96f)t=-1;a=pp.z;b=pp.y;}}
      else{t=(hy*.95f-eye.y)/d.y;if(t>0){pp=add(eye,mul(d,t));if(pp.z>0||pp.z<-dp||fabsf(pp.x)>hx)t=-1;a=pp.x+.21f;b=pp.z;}}
      if(t>0&&t<best){f A=netpat(a,b,t/fl*2.6f)*.8f;f lm=.75f;c=V(c.x*(1-A)+lm*A,c.y*(1-A)+lm*A,c.z*(1-A)+lm*A);}}}
   if(kind){f fg=1-expf(-best*.0032f);c=V(c.x*(1-fg)+.035f*fg,c.y*(1-fg)+.060f*fg,c.z*(1-fg)+.085f*fg);}
   acc[0]+=fminf(c.x,9)/ns;acc[1]+=fminf(c.y,9)/ns;acc[2]+=fminf(c.z,9)/ns;zacc+=(1/zz)/ns;}
  size_t o=(size_t)y*W+x;col[o*3]=acc[0];col[o*3+1]=acc[1];col[o*3+2]=acc[2];dep[o]=1/zacc;}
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
   f vx=(x-W*.5f)/W,vy=(y-H*.5f)/H,vg=1-.62f*ss(.28f,.86f,sqrtf(vx*vx*1.2f+vy*vy));f oo[3];
   for(int k=0;k<3;k++){f B=(ho[(j*hw+i)*3+k]*(1-a)+ho[(j*hw+i1)*3+k]*a)*(1-b)+(ho[(j1*hw+i)*3+k]*(1-a)+ho[(j1*hw+i1)*3+k]*a)*b;f G_=(b0[(qj*qw+qi)*3+k]*(1-qa)+b0[(qj*qw+qi1)*3+k]*qa)*(1-qb)+(b0[(qj1*qw+qi)*3+k]*(1-qa)+b0[(qj1*qw+qi1)*3+k]*qa)*qb;
     f c=(col[o*3+k]*(1-m)+B*m+G_*.55f)*S->exposure*vg;c=c*(2.51f*c+.03f)/(c*(2.43f*c+.59f)+.14f);oo[k]=powf(cl(c,0,1),1/2.2f);}
   f l=oo[0]*.3f+oo[1]*.59f+oo[2]*.11f;for(int k=0;k<3;k++)out[o*3+k]=(uint8_t)cl((l+(oo[k]-l)*S->sat)*S->fade*255+.5f+(((x*7+y*13+k*5)&3)-1.5f)*.3f,0,255);}
 return 0;}
