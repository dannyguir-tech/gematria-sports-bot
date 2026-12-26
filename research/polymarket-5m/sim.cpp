// Replays the order book of one market after the other. A bid of N shares waits at price q on one side, placed L ms after it could rest there, behind everything already shown at that price.
// mode 0: only joins a price where others already bid the same or more (the market really is there). mode 1: may also be first, up to 1 cent above the best bid. Never into an empty book.
// record: int32 mkt, int32 tleft_ms(before end), int8 kind(0 level size,1 best,2 trade), int8 side(0 up bids,1 down bids), int16 tick, float size, int16 bb, int16 ba   (best bid / ask of the UP book in tenths of a cent)
#include <cstdio>
#include <cstdint>
#include <vector>
#include <cstring>
#include <algorithm>
using namespace std;
#pragma pack(push,1)
struct E{int32_t m,t;int8_t k,s;int16_t p;float z;int16_t bb,ba;};
#pragma pack(pop)
int main(int c,char**v){ // events out qs lat sizes t0s(ms) t1ms
  FILE*f=fopen(v[1],"rb"); fseek(f,0,SEEK_END); long n=ftell(f)/sizeof(E); rewind(f); vector<E> e(n); if(fread(e.data(),sizeof(E),n,f)!=(size_t)n) return 1; fclose(f);
  auto lst=[](char*s){vector<int> r; for(char*p=strtok(s,",");p;p=strtok(0,",")) r.push_back(atoi(p)); return r;};
  vector<int> Q=lst(v[3]),L=lst(v[4]),N=lst(v[5]),TT=lst(v[6]); int T1=atoi(v[7]); FILE*o=fopen(v[2],"w"); fprintf(o,"m,side,q,lat,mode,t0,size,fill,tfill,ahead0,tplace,sweep\n");
  long i=0; while(i<n){ long j=i; while(j<n&&e[j].m==e[i].m) j++;
    for(int s=0;s<2;s++) for(int q:Q){ vector<const E*> x; x.reserve(1024); // what this price needs to see
      { int bb=-1,ba=-1; for(long k=i;k<j;k++){ const E&a=e[k]; if(a.t<T1) break; bool chg=(a.k!=2)&&(a.bb!=bb||a.ba!=ba); if(a.k!=2){bb=a.bb;ba=a.ba;} if(chg||(a.k==0&&a.s==s&&a.p==q)||(a.k==2&&a.s==s&&a.p<=q)) x.push_back(&a);} }
      for(int md=0;md<2;md++) for(int T0:TT) for(int l:L){
        vector<double> w(N.size(),0); vector<int> tf(N.size(),0),sw(N.size(),0); double lev=0; int bb=0,ba=1000,st=0,act=0,tp=0; double ahead=0,passed=0,a0=0; bool open=true;
        auto rest=[&](){ int B=s==0?bb:1000-ba,A=s==0?ba:1000-bb; return bb>0&&ba<1000&&A>q&&B>=(md?q-10:q); };
        for(const E*pp:x){ const E&a=*pp; if(!open) break;
          if(st==1&&a.t<=act){ if(rest()){st=2; ahead=lev; a0=lev; tp=act; passed=0;} else st=0; }
          double hit=0; int swp=0;
          if(a.k==0&&a.s==s&&a.p==q){ lev=a.z; if(st==2&&lev<ahead) ahead=lev; }
          if(a.k==2){ if(st==2){ if(a.p==q){ double u=min(ahead,(double)a.z); ahead-=u; hit=a.z-u; } else { ahead=0; hit=a.z; swp=1; } } }
          else { bb=a.bb; ba=a.ba; if(st==2){ int B=s==0?bb:1000-ba,A=s==0?ba:1000-bb; if(B<q&&ahead>0) ahead=0; if(A<=q&&A>0){ hit=1e9; swp=1; } } }
          if(hit>0){ passed+=hit; bool all=true; for(size_t b=0;b<N.size();b++){ if(w[b]<N[b]){ double z=min((double)N[b],passed); if(z>w[b]){ if(w[b]==0) tf[b]=a.t; w[b]=z; sw[b]=swp; } if(w[b]<N[b]) all=false; } } if(all) open=false; }
          if(st==0&&a.t<=T0&&a.k!=2&&rest()){ st=1; act=a.t-l; }
        }
        for(size_t b=0;b<N.size();b++) if(w[b]>0) fprintf(o,"%d,%d,%d,%d,%d,%d,%d,%.2f,%d,%.0f,%d,%d\n",e[i].m,s,q,l,md,T0/1000,N[b],w[b],tf[b],a0,tp,sw[b]);
      } }
    i=j; }
  fclose(o); }
