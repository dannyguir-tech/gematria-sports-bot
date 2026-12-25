// Same signals as sim.cpp, other ways to sell: fixed exit rules after a copied buy, and "out on the wallet's first sale".
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std;
static const double K0=206.9e6*84.99, KC=30.0*1.073e9, FA=.00625, DAY=86400.0;
static const double TIER[][2]={{420,.0125},{1470,.012},{2460,.0115},{3440,.011},{4420,.0105},{9820,.01},{14740,.0095},{19650,.009},{24560,.0085},{29470,.008},{34380,.0075},{39300,.007},{44210,.0065},{49120,.006},{54030,.0055},{98240,.005}};
static double fee(double q,double b,bool amm){ if(!amm) return .0125; double mc=q/b*1e9; for(auto&t:TIER) if(mc<t[0]) return t[1]; return .003; }
#pragma pack(push,1)
struct Row{ int32_t id; uint64_t w; double t; float gap[3],run[3],stdy[3],quick,letrun,f3,f10,firstsale; };
#pragma pack(pop)
static vector<Row> OUT;
struct Tree{ int n; vector<double> mn; 
  void build(const vector<double>&p,double sg){ n=1; while(n<(int)p.size()) n<<=1; mn.assign(2*n,1e300); for(size_t i=0;i<p.size();i++) mn[n+i]=sg*p[i]; for(int i=n-1;i>0;i--) mn[i]=min(mn[2*i],mn[2*i+1]); }
  int first(int a,double x){ if(a>=n) return -1; int i=a+n; if(mn[i]<=x) return a; while(i>1){ if(!(i&1)&&mn[i+1]<=x){ i=i+1; while(i<n){ i<<=1; if(mn[i]>x) i++; } return i-n; } i>>=1; } return -1; } };
struct Pol{ double stop,tp,frac,trail,early,need,mx; };
static const Pol RUN={-.25,.40,.5,.25,60,.15,240}, STD={-.20,.30,.7,.15,45,.10,120}, QCK={-.15,.25,1,0,0,0,15}, LET={-.50,1.0,.5,.50,0,0,1440};
extern "C" {
size_t rowsize(){ return sizeof(Row); }
void* rows(){ return OUT.data(); }
size_t run(int64_t n,const int32_t*id,const double*ts,const uint8_t*amm,const uint8_t*buy,const uint64_t*w,const float*sol,const float*tok,const float*qc,const double*t0,const uint64_t*dev,const uint64_t*payer,double dataEnd,double minBuy){
  OUT.clear(); vector<double> T,Q,B,P; vector<pair<uint64_t,int>> G; Tree lo,hi;
  for(int64_t a=0;a<n;){ int64_t z=a; while(z<n&&id[z]==id[a]) z++; int m=(int)(z-a); int c=id[a];
    T.resize(m);Q.resize(m);B.resize(m);P.resize(m);
    for(int i=0;i<m;i++){ int64_t k=a+i; T[i]=ts[k]; if(i&&T[i]<T[i-1]) T[i]=T[i-1];
      if(!amm[k]){ Q[i]=qc[k]; B[i]=KC/Q[i]; }
      else{ double s=sol[k],x=tok[k],pe=(buy[k]?s*(1-FA):s/(1-FA))/x,b=(x+sqrt(x*x+4*K0/pe))/2; if(buy[k]) b-=x; if(!(b>0)) b=1; B[i]=b; Q[i]=K0/b; }
      P[i]=Q[i]/B[i]; }
    for(int i=1;i+1<m;i++) if(amm[a+i]&&amm[a+i-1]&&amm[a+i+1]){ double x=fabs(log(P[i]/P[i-1])),y=fabs(log(P[i+1]/P[i])),v=fabs(log(P[i+1]/P[i-1])); if(x>.08&&y>.08&&v<.03){ P[i]=P[i-1];Q[i]=Q[i-1];B[i]=B[i-1]; } }
    lo.build(P,1); hi.build(P,-1);
    G.clear(); for(int i=0;i<m;i++) G.push_back({w[a+i],i}); sort(G.begin(),G.end());
    auto at=[&](double t){ return int(upper_bound(T.begin(),T.end(),t)-T.begin())-1; };
    auto sell=[&](int k,double x){ double f=fee(Q[k],B[k],amm[a+k]); return Q[k]*x/(B[k]+x)*(1-f)*(1-.005)-.001; };
    auto toks=[&](int e){ double f=fee(Q[e],B[e],amm[a+e]),pay=(.5-.001)*(1-f); return B[e]*pay/(Q[e]+pay)*(1-.005); };
    auto pol=[&](double te,const Pol&p,double sd){ int e=at(te); double x=toks(e),p0=P[e],end=min(dataEnd,te+p.mx*60); int kend=at(end); const int INF=1<<30;
      int ks=lo.first(e+1,(1+p.stop)*p0),kt=hi.first(e+1,-(1+p.tp)*p0); if(ks<0||ks>kend) ks=INF; if(kt<0||kt>kend) kt=INF; int k1=min(ks,kt);
      if(p.early>0){ double te2=te+p.early*60; if(te2<=end){ int ke=at(te2)+1,kn=hi.first(e+1,-(1+p.need)*p0); if((kn<0||kn>=ke)&&(ke<=k1)) return sell(at(te2),x)/.5-1; } }
      if(k1==INF) return sell(kend,x)/.5-1;
      if(k1==ks) return sell(at(T[ks]+sd),x)/.5-1;
      double got=sell(at(T[kt]+sd),x*p.frac); if(p.frac>=1) return got/.5-1;
      double rest=x*(1-p.frac),pk=P[kt]; for(int k=kt+1;k<=kend;k++){ if(P[k]>pk) pk=P[k]; if(P[k]<=pk*(1-p.trail)||P[k]<=(1+p.stop)*p0) return (got+sell(at(T[k]+sd),rest))/.5-1; }
      return (got+sell(kend,rest))/.5-1; };
    static const double DL[3]={3,10,30};
    for(size_t g=0;g<G.size();){ size_t h=g; while(h<G.size()&&G[h].first==G[g].first) h++;
      uint64_t who=G[g].first; int i0=-1; size_t js=g;
      if(who!=dev[c]&&who!=payer[c]) for(size_t j=g;j<h;j++){ int i=G[j].second; if(!buy[a+i]) break; if(sol[a+i]>=minBuy){ i0=i; js=j; break; } }
      if(i0>=0){ Row r; double t=T[i0]; r.id=c;r.w=who;r.t=t; int fs=-1; for(size_t j=js;j<h;j++){ int i=G[j].second; if(T[i]>t+DAY) break; if(!buy[a+i]){ fs=i; break; } } r.firstsale=fs>=0?T[fs]-t:-1;
        for(int d=0;d<3;d++){ double te=t+DL[d]; r.gap[d]=P[at(te)]/P[i0]-1; r.run[d]=pol(te,RUN,3); r.stdy[d]=pol(te,STD,3); }
        r.quick=pol(t+3,QCK,3); r.letrun=pol(t+3,LET,3);
        for(int d=0;d<2;d++){ double te=t+DL[d]; int e=at(te); double x=toks(e),xm=fs>=0?T[fs]+DL[d]:1e300; int s=lo.first(e+1,.7*P[e]); double xs=s>=0&&s<m?T[s]+DL[d]:1e300,xx=min(min(xm,xs),min(te+DAY,dataEnd)); if(xx<te) xx=te; (d?r.f10:r.f3)=sell(at(xx),x)/.5-1; }
        OUT.push_back(r); }
      g=h; }
    a=z; }
  return OUT.size(); }
}
