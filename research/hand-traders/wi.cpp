// same entries, different exits: what would a hand trader have made with a stop and a time limit? 0.5 SOL, entry = right after the trader's own first buy
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std;
static const double K0=206.9e6*84.99, KC=30.0*1.073e9, FA=.00625, DAY=86400.0;
static const double TIER[][2]={{420,.0125},{1470,.012},{2460,.0115},{3440,.011},{4420,.0105},{9820,.01},{14740,.0095},{19650,.009},{24560,.0085},{29470,.008},{34380,.0075},{39300,.007},{44210,.0065},{49120,.006},{54030,.0055},{98240,.005}};
static double fee(double q,double b,bool amm){ if(!amm) return .0125; double mc=q/b*1e9; for(auto&t:TIER) if(mc<t[0]) return t[1]; return .003; }
static const int NV=12; // stop, time limit (s), take profit (0 = none), own exit too?
static const double V[NV][4]={{0,1e9,0,1},{.3,1e9,0,1},{.2,1e9,0,1},{.15,1e9,0,1},{0,120,0,1},{.2,120,0,1},{.2,300,0,1},{.3,300,0,1},{.2,120,0,0},{.2,300,0,0},{.2,600,.5,0},{0,300,0,0}};
#pragma pack(push,1)
struct Row{ int32_t id; uint64_t w; float v[NV]; float mc,dd,age,hold; uint8_t amm; };
#pragma pack(pop)
static vector<Row> OUT;
extern "C" { size_t rowsize(){return sizeof(Row);} void* rows(){return OUT.data();}
size_t run(int64_t n,const int32_t*id,const double*ts,const uint8_t*amm,const uint8_t*buy,const uint64_t*w,const float*sol,const float*tok,const float*qc,const double*t0,const uint64_t*ws,int64_t nws,double dataEnd,double react){
  OUT.clear(); vector<double> T,Q,B,P; vector<pair<uint64_t,int>> G;
  for(int64_t a=0;a<n;){ int64_t z=a; while(z<n&&id[z]==id[a]) z++; int m=(int)(z-a); T.resize(m);Q.resize(m);B.resize(m);P.resize(m); G.clear();
    for(int i=0;i<m;i++) if(binary_search(ws,ws+nws,w[a+i])) G.push_back({w[a+i],i});
    if(G.empty()){a=z;continue;}
    for(int i=0;i<m;i++){ int64_t k=a+i; T[i]=ts[k]; if(i&&T[i]<T[i-1]) T[i]=T[i-1];
      if(!amm[k]){ Q[i]=qc[k]; B[i]=KC/Q[i]; } else { double s=sol[k],x=tok[k],pe=(buy[k]?s*(1-FA):s/(1-FA))/x,b=(x+sqrt(x*x+4*K0/pe))/2; if(buy[k]) b-=x; if(!(b>0)) b=1; B[i]=b; Q[i]=K0/b; } P[i]=Q[i]/B[i]; }
    for(int i=1;i+1<m;i++) if(amm[a+i]&&amm[a+i-1]&&amm[a+i+1]){ double x=fabs(log(P[i]/P[i-1])),y=fabs(log(P[i+1]/P[i])),v=fabs(log(P[i+1]/P[i-1])); if(x>.08&&y>.08&&v<.03){ P[i]=P[i-1];Q[i]=Q[i-1];B[i]=B[i-1]; } }
    vector<double> PK(m); PK[0]=P[0]; for(int i=1;i<m;i++) PK[i]=max(PK[i-1],P[i]);
    sort(G.begin(),G.end()); auto at=[&](double t){ return int(upper_bound(T.begin(),T.end(),t)-T.begin())-1; };
    auto sell=[&](int k,double x){ double f=fee(Q[k],B[k],amm[a+k]); return Q[k]*x/(B[k]+x)*(1-f)*(1-.005)-.001; };
    for(size_t g=0;g<G.size();){ size_t h=g; while(h<G.size()&&G[h].first==G[g].first) h++; int i0=-1; size_t js=g; double pre=0;
      for(size_t j=g;j<h;j++){ int i=G[j].second; if(!buy[a+i]) break; if(sol[a+i]>=.1){ i0=i; js=j; break; } pre+=tok[a+i]; }
      if(i0>=0&&T[i0]+DAY<=dataEnd){ double t=T[i0]; Row r; r.id=id[a]; r.w=G[g].first; r.mc=P[i0]*1e9; r.dd=P[i0]/PK[i0]; r.age=t-t0[id[a]]; r.amm=amm[a+i0];
        double bt=pre,st=0; int half=-1; for(size_t j=js;j<h;j++){ int i=G[j].second; if(T[i]>t+DAY) break; if(buy[a+i]) bt+=tok[a+i]; else st+=tok[a+i]; if(half<0&&st>=.5*bt) half=i; }
        r.hold=half>=0?T[half]-t:-1; int e=i0; double f=fee(Q[e],B[e],amm[a+e]),pay=(.5-.001)*(1-f),x=B[e]*pay/(Q[e]+pay)*(1-.005),p0=P[e]; double cap=t+DAY; int kcap=at(cap);
        for(int v=0;v<NV;v++){ double lim=min(cap,t+V[v][1]); int kx=at(lim); if(V[v][3]&&half>=0&&T[half]<=lim) kx=min(kx,half-1>e?half-1:e); 
          // stop / take profit: first trade that crosses, then react seconds later
          for(int i=e+1;i<=kx;i++){ bool s=V[v][0]>0&&P[i]<=p0*(1-V[v][0]), u=V[v][2]>0&&P[i]>=p0*(1+V[v][2]); if(s||u){ int k=at(T[i]+react); kx=min(kcap,max(k,i)); break; } }
          r.v[v]=(float)(sell(kx,x)/.5-1); }
        OUT.push_back(r); }
      g=h; }
    a=z; }
  return OUT.size(); } }
