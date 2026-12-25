// One coin after the other: every wallet's first buy (>= 0.1 SOL) is a signal; what does somebody make who copies it d seconds later?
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
struct Row{ int32_t id; uint64_t w; double t; float age,mc,buy,buyers,n60,vol60,chg60,chg300,dd; float cost,pnl,pnlcut,hold; int32_t ntr; uint8_t amm,flags; float m[4],ms[4],mcut[2],mscut[2],xs3,xs10,peak4h; };
#pragma pack(pop)
static vector<Row> OUT;
struct Tree{ int n; vector<double> mn; 
  void build(const vector<double>&p){ n=1; while(n<(int)p.size()) n<<=1; mn.assign(2*n,1e300); for(size_t i=0;i<p.size();i++) mn[n+i]=p[i]; for(int i=n-1;i>0;i--) mn[i]=min(mn[2*i],mn[2*i+1]); }
  // first index >= a with value <= x, or -1
  int first(int a,double x){ if(a>=n) return -1; int i=a+n; if(mn[i]<=x) return a; while(i>1){ if(!(i&1)&&mn[i+1]<=x){ i=i+1; while(i<n){ i<<=1; if(mn[i]>x) i++; } return i-n; } i>>=1; } return -1; } };
static const double DELAY[4]={1,3,10,30};
extern "C" {
size_t rowsize(){ return sizeof(Row); }
void* rows(){ return OUT.data(); }
// rows sorted by coin, slot, idx. t0/dev/payer per coin id. dataEnd: last second of data in this stretch (positions that reach it are flagged)
size_t run(int64_t n,const int32_t*id,const double*ts,const uint8_t*amm,const uint8_t*buy,const uint64_t*w,const float*sol,const float*tok,const float*qc,const double*t0,const uint64_t*dev,const uint64_t*payer,double dataEnd,double minBuy){
  OUT.clear(); vector<double> T,Q,B,P,VS; vector<int> NB; vector<pair<uint64_t,int>> G; Tree tr;
  for(int64_t a=0;a<n;){ int64_t z=a; while(z<n&&id[z]==id[a]) z++; int m=(int)(z-a); int c=id[a];
    T.resize(m);Q.resize(m);B.resize(m);P.resize(m);VS.assign(m+1,0);NB.assign(m,0);
    for(int i=0;i<m;i++){ int64_t k=a+i; T[i]=ts[k]; if(i&&T[i]<T[i-1]) T[i]=T[i-1];
      if(!amm[k]){ Q[i]=qc[k]; B[i]=KC/Q[i]; }
      else{ double s=sol[k],x=tok[k],pe=(buy[k]?s*(1-FA):s/(1-FA))/x,b=(x+sqrt(x*x+4*K0/pe))/2; if(buy[k]) b-=x; if(!(b>0)) b=1; B[i]=b; Q[i]=K0/b; }
      P[i]=Q[i]/B[i]; VS[i+1]=VS[i]+sol[k]; }
    // one-trade price spikes in the pool: keep the state before
    for(int i=1;i+1<m;i++) if(amm[a+i]&&amm[a+i-1]&&amm[a+i+1]){ double x=fabs(log(P[i]/P[i-1])),y=fabs(log(P[i+1]/P[i])),v=fabs(log(P[i+1]/P[i-1])); if(x>.08&&y>.08&&v<.03){ P[i]=P[i-1];Q[i]=Q[i-1];B[i]=B[i-1]; } }
    G.clear(); for(int i=0;i<m;i++) G.push_back({w[a+i],i}); sort(G.begin(),G.end());
    for(size_t g=0;g<G.size();){ size_t h=g; while(h<G.size()&&G[h].first==G[g].first) h++; for(size_t j=g;j<h;j++) if(buy[a+G[j].second]){ NB[G[j].second]=1; break; } g=h; }
    for(int i=1;i<m;i++) NB[i]+=NB[i-1];
    vector<double> PK(m); PK[0]=P[0]; for(int i=1;i<m;i++) PK[i]=max(PK[i-1],P[i]);
    tr.build(P);
    auto at=[&](double t){ return int(upper_bound(T.begin(),T.end(),t)-T.begin())-1; };
    auto sell=[&](int k,double x){ double f=fee(Q[k],B[k],amm[a+k]); return Q[k]*x/(B[k]+x)*(1-f)*(1-.005)-.001; };
    auto mark=[&](int k,double x){ return x>0? Q[k]*x/(B[k]+x)*(1-fee(Q[k],B[k],amm[a+k])):0.; };
    for(size_t g=0;g<G.size();){ size_t h=g; while(h<G.size()&&G[h].first==G[g].first) h++;
      uint64_t who=G[g].first; int i0=-1; size_t js=g; double pre=0;
      if(who!=dev[c]&&who!=payer[c]) for(size_t j=g;j<h;j++){ int i=G[j].second; if(!buy[a+i]) break; if(sol[a+i]>=minBuy){ i0=i; js=j; break; } pre+=tok[a+i]; }
      if(i0>=0){ double t=T[i0],cut=(floor(t/DAY)+1)*DAY; Row r; memset(&r,0,sizeof r);
        r.id=c;r.w=who;r.t=t;r.age=t-t0[c];r.amm=amm[a+i0];r.mc=P[i0]*1e9;r.buy=sol[a+i0];r.buyers=NB[i0];
        int k60=at(t-60),k300=at(t-300); r.n60=i0-k60;r.vol60=VS[i0+1]-VS[k60+1];r.chg60=k60>=0?P[i0]/P[k60]-1:NAN;r.chg300=k300>=0?P[i0]/P[k300]-1:NAN;r.dd=P[i0]/PK[i0];
        double bt=pre,st=0,cost=0,got=0,bC=0,sC=0,cC=0,gC=0,stot=0,btot=pre; int half=-1,nt=0; bool in=false;
        for(size_t j=js;j<h;j++){ int i=G[j].second; if(T[i]>t+DAY) break; double s=sol[a+i],x=tok[a+i]; nt++;
          if(buy[a+i]){ double y=amm[a+i]?s:s*1.0125; cost+=y; bt+=x; if(T[i]<=cut){cC+=y;bC+=x;} }
          else{ double y=amm[a+i]?s:s*(1-.0125); if(st+x>bt*1.02) {in=true; double ok=max(0.,bt-st); y*=x>0?ok/x:0; x=ok;} got+=y; st+=x; if(T[i]<=cut){gC+=y;sC+=x;} if(half<0&&st>=.5*bt) half=i; } }
        bC+=pre; int kend=at(t+DAY),kcut=at(cut);
        r.cost=cost;r.pnl=got+mark(kend,bt-st)-cost;r.pnlcut=gC+mark(kcut,bC-sC)-cC;r.hold=half>=0?T[half]-t:-1;r.ntr=nt;
        r.flags=(in?1:0)|(t+DAY>dataEnd?2:0);
        for(int d=0;d<4;d++){ double te=t+DELAY[d]; int e=at(te); double f=fee(Q[e],B[e],amm[a+e]),pay=(.5-.001)*(1-f),x=B[e]*pay/(Q[e]+pay)*(1-.005),p0=P[e]; double cap=min(te+DAY,dataEnd);
          double xl=half>=0?T[half]+DELAY[d]:1e300,xm=min(xl,cap); int s=tr.first(e+1,.7*p0); double xs=s>=0&&s<m?T[s]+DELAY[d]:1e300,xx=min(xm,xs); if(xm<te) xm=te; if(xx<te) xx=te;
          r.m[d]=sell(at(xm),x)/.5-1; r.ms[d]=sell(at(xx),x)/.5-1;
          if(d==1||d==2){ int q=d-1; r.mcut[q]=xm>cut&&te<=cut?sell(at(cut),x)/.5-1:(te>cut?0:r.m[d]); r.mscut[q]=xx>cut&&te<=cut?sell(at(cut),x)/.5-1:(te>cut?0:r.ms[d]); if(d==1) r.xs3=xx-te; else r.xs10=xx-te; } }
        int k4=at(t+4*3600),e3=at(t+3); double pk=0; for(int i=e3;i<=k4&&i<e3+20000;i++) pk=max(pk,P[i]); r.peak4h=pk/P[e3];
        OUT.push_back(r); }
      g=h; }
    a=z; }
  return OUT.size(); }
}
