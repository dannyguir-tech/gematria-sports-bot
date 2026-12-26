// Order book replay of BTC 5 minute rounds for a bot that knows the odds ten times a second (Binance + settlement feed mixed with the book's own price)
//  T takes the shown ask when odds - ask - fee >= edge; the order is matched lat ms later, only at the ask it saw or better
//  M leaves one bid per side at the highest price that still has the edge (joins the best bid or improves it, never crosses); moves or cancels it when the odds change; every change arrives lat ms later
//  N always joins the best bid, no odds
// events: int32 mkt, int32 tleft_ms, int8 kind(0 level,1 trade,2 clear), int8 side(0 up bids,1 down bids), int16 tick, float size, int16 bb, int16 ba.  odds: per market 3000 floats (logit of the model odds at every 0.1 s) + 300x3 weights
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
#include <cstring>
#include <algorithm>
#include <cmath>
using namespace std;
#pragma pack(push,1)
struct E{int32_t m,t;int8_t k,s;int16_t p;float z;int16_t bb,ba;};
struct F{int32_t m;float z[3000];};
#pragma pack(pop)
static inline double lg(double x){ x=min(max(x,.0015),.9985); return log(x/(1-x)); }
int main(int c,char**v){ // events odds weights out fee
  auto rd=[](const char*n,long&k,size_t z){FILE*f=fopen(n,"rb"); fseek(f,0,SEEK_END); k=ftell(f)/z; rewind(f); return f;};
  long n,nf,nw; FILE*f=rd(v[1],n,sizeof(E)); vector<E> e0(n); if((long)fread(e0.data(),sizeof(E),n,f)!=n) return 1; fclose(f);
  f=rd(v[2],nf,sizeof(F)); vector<F> fr(nf); if((long)fread(fr.data(),sizeof(F),nf,f)!=nf) return 1; fclose(f);
  f=rd(v[3],nw,4); vector<float> W(nw); if((long)fread(W.data(),4,nw,f)!=nw) return 1; fclose(f);
  FILE*o=fopen(v[4],"w"); double fee=atof(v[5]); fprintf(o,"m,bot,lat,edge,side,q,size,tfill,odds,odds5,age\n");
  const int LT[5]={100,200,300,500,1000},LM[5]={30,100,250,500,1000}; const double Es[4]={5,10,20,40}; const double NN=100,cap=300; static float lev[2][1001];
  long i=0; vector<E> e; vector<float> P;
  while(i<n){ long j=i; while(j<n&&e0[j].m==e0[i].m) j++; const F*fv=0; for(auto&x:fr) if(x.m==e0[i].m) fv=&x; if(!fv){i=j;continue;}
    // merge with a tick every 0.1 s
    e.clear(); P.clear(); { int nx=300000; int bb=0,ba=1000; for(long k=i;k<j;k++){ while(nx>=0&&nx>e0[k].t){ E y{}; y.m=e0[i].m; y.t=nx; y.k=3; y.bb=bb; y.ba=ba; e.push_back(y); nx-=100; } e.push_back(e0[k]); if(e0[k].k!=1&&e0[k].k!=3){ bb=e0[k].bb; ba=e0[k].ba; } } }
    long N=e.size(); { int bb=0,ba=1000; for(long k=0;k<N;k++){ if(e[k].k!=1){ bb=e[k].bb; ba=e[k].ba; } int a=(300000-e[k].t)/100; float p=NAN; if(a>=50&&a<2980&&bb>0&&ba<1000&&ba>bb){ const float*w=&W[(a/10)*3]; double x=w[0]+w[1]*lg((bb+ba)/2000.)+w[2]*fv->z[a]; p=1000/(1+exp(-x)); } P.push_back(p); } }
    auto oddsAt=[&](int t)->double{ long lo=0,hi=N-1; while(lo<hi){ long m=(lo+hi)/2; if(e[m].t>t) lo=m+1; else hi=m; } return P[lo]; };
    for(int bot=0;bot<3;bot++) for(int li=0;li<5;li++) for(double ed:Es){ if(bot==2&&ed>5) continue; int l=bot==0?LT[li]:LM[li];
      memset(lev,0,sizeof lev); int bb=0,ba=1000; struct Q{int st=0,p=0,at=0,cat=-1,t0=0; double ah=0,rem=0,got=0; int cool=1<<30;} q[2];
      auto rec=[&](int s,int p,double z,int t,double od,int age){ double o5=oddsAt(max(t-5000,2100)); if(s){ od=1000-od; o5=1000-o5; } fprintf(o,"%d,%c,%d,%.0f,%d,%d,%.1f,%d,%.0f,%.0f,%d\n",e0[i].m,"TMN"[bot],l,ed,s,p,z,t,od,o5,age); q[s].got+=z; };
      double lastP=NAN;
      for(long k=0;k<N;k++){ const E&x=e[k]; int t=x.t;
        for(int s=0;s<2;s++){ Q&a=q[s]; int A=s==0?ba:1000-bb;
          if(bot==0){ if(a.st==1&&t<=a.at){ if(A<=a.p&&A>0&&A<1000){ double z=min(NN,(double)lev[1-s][1000-A]); if(z>=5) rec(s,A,z,a.at,lastP,l); } a.st=0; a.cool=a.at-3000; } }
          else { if(a.st==1&&t<=a.at){ if(A>a.p&&bb>0&&ba<1000){ a.st=2; a.ah=lev[s][a.p]; a.rem=NN; a.cat=-1; a.t0=a.at; } else a.st=0; }
                 if(a.st==2&&a.cat>=0&&t<=a.cat){ a.st=0; a.cat=-1; } } }
        if(x.k==2) memset(lev,0,sizeof lev);
        if(x.k==0) lev[x.s][x.p]=x.z; if(x.k!=1){ bb=x.bb; ba=x.ba; }
        if(P[k]==P[k]) lastP=P[k];
        if(bot>0&&x.k!=3) for(int s=0;s<2;s++){ Q&a=q[s]; if(a.st!=2) continue; double hit=0; int A=s==0?ba:1000-bb,B=s==0?bb:1000-ba;
          if(x.k==1&&x.s==s&&x.p<=a.p){ if(x.p==a.p){ double u=min(a.ah,(double)x.z); a.ah-=u; hit=x.z-u; } else { a.ah=0; hit=x.z; } }
          if(x.k==0&&x.s==s&&x.p==a.p&&x.z<a.ah) a.ah=x.z;
          if(x.k==0){ if(B<a.p) a.ah=0; if(A<=a.p&&A>0) hit=1e9; }
          if(hit>0){ double z=min(hit,a.rem); a.rem-=z; rec(s,a.p,z,t,lastP,a.t0-t); if(a.rem<=0.01){a.st=0;a.cat=-1;} } }
        bool stop=t<10000||t>295000;
        for(int s=0;s<2;s++){ Q&a=q[s]; int B=s==0?bb:1000-ba,A=s==0?ba:1000-bb; bool ok=!stop&&bb>0&&ba<1000&&ba>bb&&P[k]==P[k]; double fa=s==0?P[k]:1000-P[k];
          if(bot==0){ if(a.st==0&&ok&&t<=a.cool&&a.got<cap){ double q0=A/1000.,cost=A+1000*fee*q0*(1-q0); if(fa-cost>=ed&&A<=990&&A>=10){ a.st=1; a.p=A; a.at=t-l; } } }
          else { int tk=(B<40||B>=960)?1:10; int want=0; if(ok&&B>=10&&B<=990){ if(bot==2) want=B; else { int mx=min((int)floor((fa-ed)/tk)*tk,A-tk); if(mx>=B) want=mx; } }
                 if(a.st==0&&want&&a.got<cap){ a.st=1; a.p=want; a.at=t-l; } else if(a.st==2&&a.cat<0&&want!=a.p) a.cat=t-l; } }
      } }
    i=j; }
  fclose(o); }
