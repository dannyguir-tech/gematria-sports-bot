// One coin after the other: at each decision moment everything that is known, and what a buyer makes with 14 ways to sell.
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std;
static const double K0=206.9e6*84.99, KC=30.0*1.073e9, FA=.00625, DAY=86400.0;
static const double TIER[][2]={{420,.0125},{1470,.012},{2460,.0115},{3440,.011},{4420,.0105},{9820,.01},{14740,.0095},{19650,.009},{24560,.0085},{29470,.008},{34380,.0075},{39300,.007},{44210,.0065},{49120,.006},{54030,.0055},{98240,.005}};
static double fee(double q,double b,bool amm){ if(!amm) return .0125; double mc=q/b*1e9; for(auto&t:TIER) if(mc<t[0]) return t[1]; return .003; }
enum{NE=14,NX=88};
#pragma pack(push,1)
struct Row{ int32_t id; double t; uint8_t amm,kind; float x[NX],y3[NE],y10[NE],peak4h,crash; };
struct Coin{ int32_t id; int32_t m; float peak1h,peak24h,vol,grad,last,dev,bun; };
#pragma pack(pop)
static vector<Row> OUT; static vector<Coin> CO;
struct Tree{ int n; vector<double> mn;
  void build(const vector<double>&p,double sg){ n=1; while(n<(int)p.size()) n<<=1; mn.assign(2*n,1e300); for(size_t i=0;i<p.size();i++) mn[n+i]=sg*p[i]; for(int i=n-1;i>0;i--) mn[i]=min(mn[2*i],mn[2*i+1]); }
  int first(int a,double x){ if(a>=n) return -1; int i=a+n; if(mn[i]<=x) return a; while(i>1){ if(!(i&1)&&mn[i+1]<=x){ i=i+1; while(i<n){ i<<=1; if(mn[i]>x) i++; } return i-n; } i>>=1; } return -1; } };
struct Pol{ double stop,tp,frac,trail,early,need,mx; };
static const Pol RUN={-.25,.40,.5,.25,60,.15,240}, STD={-.20,.30,.7,.15,45,.10,120}, QCK={-.15,.25,1,0,0,0,15}, LET={-.50,1.0,.5,.50,0,0,1440}, SCP={-.10,.15,1,0,0,0,5}, DBL={-.30,1.0,1,0,0,0,240};
static const double AGES[]={10,20,40,60,90,120,180,240,360,480,660,900,1200,1800,2400,3600,4800,7200,10800,14400,21600,28800,43200,64800,86400,129600,172800};
static const double LEV[]={50,75,100,150,200,300,400,600,1000,2000,4000,8000,20000};
extern "C" {
size_t rowsize(){ return sizeof(Row); } void* rows(){ return OUT.data(); } size_t coinsize(){ return sizeof(Coin); } void* coins(){ return CO.data(); } size_t ncoins(){ return CO.size(); }
// wallet tables: one per day dd0+k, sorted by wallet, KW columns: n,own,roi,wr,sk,dump,nosell,fast
enum{KW=8};
size_t run(int64_t n,const int32_t*id,const double*ts,const uint8_t*amm,const uint8_t*buy,const uint64_t*w,const float*sol,const float*tok,const float*qc,const double*t0,const uint64_t*dev,const uint64_t*payer,double dataEnd,int nd,int dd0,const int64_t*wn,const uint64_t*const*ww,const float*const*wf,double firstT){
  OUT.clear(); CO.clear(); vector<double> T,Q,B,P,VS,VB,PK,LG; vector<int> CB,NH,wi,fb,ub,stamp,stampS; vector<pair<uint64_t,int>> G; vector<uint64_t> UW; vector<double> bal,ct,bt,st,bv; vector<const float*> LK; vector<int> LD; Tree lo,hi; vector<double> tmp,buys;
  for(int64_t a=0;a<n;){ int64_t z=a; while(z<n&&id[z]==id[a]) z++; int m=(int)(z-a); int c=id[a];
    T.resize(m);Q.resize(m);B.resize(m);P.resize(m);VS.assign(m+1,0);VB.assign(m+1,0);CB.assign(m+1,0);LG.assign(m+1,0);
    for(int i=0;i<m;i++){ int64_t k=a+i; T[i]=ts[k]; if(i&&T[i]<T[i-1]) T[i]=T[i-1];
      if(!amm[k]){ Q[i]=qc[k]; B[i]=KC/Q[i]; }
      else{ double s=sol[k],x=tok[k],pe=(buy[k]?s*(1-FA):s/(1-FA))/x,b=(x+sqrt(x*x+4*K0/pe))/2; if(buy[k]) b-=x; if(!(b>0)) b=1; B[i]=b; Q[i]=K0/b; }
      P[i]=Q[i]/B[i]; VS[i+1]=VS[i]+sol[k]; VB[i+1]=VB[i]+(buy[k]?sol[k]:0); CB[i+1]=CB[i]+(buy[k]?1:0); }
    for(int i=1;i+1<m;i++) if(amm[a+i]&&amm[a+i-1]&&amm[a+i+1]){ double x=fabs(log(P[i]/P[i-1])),y=fabs(log(P[i+1]/P[i])),v=fabs(log(P[i+1]/P[i-1])); if(x>.08&&y>.08&&v<.03&&T[i+1]-T[i]<.45){ P[i]=P[i-1];Q[i]=Q[i-1];B[i]=B[i-1]; } }
    for(int i=1;i<m;i++){ double v=log(P[i]/P[i-1]); LG[i+1]=LG[i]+v*v; }
    PK.resize(m); PK[0]=P[0]; for(int i=1;i<m;i++) PK[i]=max(PK[i-1],P[i]);
    auto at=[&](double t){ return int(upper_bound(T.begin(),T.end(),t)-T.begin())-1; };
    int ig=-1; for(int i=0;i<m;i++) if(amm[a+i]){ ig=i; break; }
    G.clear(); for(int i=0;i<m;i++) G.push_back({w[a+i],i}); sort(G.begin(),G.end());
    wi.resize(m); UW.clear(); fb.clear(); for(size_t g=0;g<G.size();){ size_t h=g; int u=(int)UW.size(),f=-1; while(h<G.size()&&G[h].first==G[g].first){ wi[G[h].second]=u; if(f<0&&buy[a+G[h].second]) f=G[h].second; h++; } UW.push_back(G[g].first); fb.push_back(f); g=h; }
    int U=(int)UW.size(); int ud=-1,up=-1; { auto q=lower_bound(UW.begin(),UW.end(),dev[c]); if(q!=UW.end()&&*q==dev[c]) ud=int(q-UW.begin()); q=lower_bound(UW.begin(),UW.end(),payer[c]); if(q!=UW.end()&&*q==payer[c]) up=int(q-UW.begin()); }
    bal.assign(U,0);ct.assign(U,0);bt.assign(U,0);st.assign(U,0);NH.assign(m,0);
    // launch block and first 10 s
    vector<uint8_t> isB(U,0),isS(U,0); double bunL=0,snpL=0; for(int i=0;i<m&&T[i]<=T[0]+10;i++) if(buy[a+i]&&wi[i]!=ud&&wi[i]!=up){ if(T[i]<=T[0]+.6){ isB[wi[i]]=1; bunL+=tok[a+i]; } isS[wi[i]]=1; snpL+=tok[a+i]; }
    vector<int> F20; for(int i=0;i<m&&F20.size()<20;i++) if(buy[a+i]&&fb[wi[i]]==i&&wi[i]!=ud&&wi[i]!=up) F20.push_back(wi[i]);
    { Coin q; q.id=c;q.m=m; int k1=at(T[0]+3600),k24=at(T[0]+DAY); q.peak1h=PK[k1]*1e9;q.peak24h=PK[k24]*1e9;q.vol=VS[m];q.grad=ig>=0?T[ig]-T[0]:-1;q.last=P[m-1]*1e9;double db=0;for(int i=0;i<m&&T[i]<=T[0]+.6;i++) if(buy[a+i]&&(wi[i]==ud||wi[i]==up)) db+=tok[a+i]; q.dev=db/1e9;q.bun=bunL/1e9; CO.push_back(q); }
    if(m>=30){
      lo.build(P,1); hi.build(P,-1);
      vector<pair<double,int>> M; for(double g:AGES) M.push_back({T[0]+g,0});
      { size_t l=0; const size_t nl=sizeof(LEV)/sizeof(LEV[0]); double p0=P[0]*1e9; while(l<nl&&LEV[l]<=p0) l++; for(int i=1;i<m&&l<nl;i++) if(P[i]*1e9>=LEV[l]){ while(l<nl&&P[i]*1e9>=LEV[l]) l++; M.push_back({T[i],1}); } }
      if(T[m-1]-T[0]>5400){ double lw=-1e18; int k3=0,k21=0,cnt=0; for(int i=1;i<m&&cnt<6;i++){ while(T[k3]<T[i]-300) k3++; while(T[k21]<T[i]-2100) k21++; if(T[i]-T[0]<3600||T[i]-lw<3600) continue; int n3=i-k3+1,nb=k3-k21; if(n3>=20&&nb<=10&&k3>0&&P[i]/P[k3-1]>=1.2){ M.push_back({T[i],2}); lw=T[i]; cnt++; } } }
      sort(M.begin(),M.end());
      auto sell=[&](int k,double x){ double f=fee(Q[k],B[k],amm[a+k]); return Q[k]*x/(B[k]+x)*(1-f)*(1-.005)-.001; };
      auto toks=[&](int e){ double f=fee(Q[e],B[e],amm[a+e]),pay=(.5-.001)*(1-f); return B[e]*pay/(Q[e]+pay)*(1-.005); };
      auto sold=[&](int e){ if(amm[a+e]) return false; double pay=(.5-.001)*(1-.0125); return B[e]-279.9e6<1.05*B[e]*pay/(Q[e]+pay); };
      auto ent=[&](double te,double d)->double{ int e=at(te); if(!sold(e)) return te; if(ig<=e) return -1; return max(te,T[ig]+d); };
      auto out=[&](double ts){ int k=at(ts); if(!amm[a+k]&&B[k]-279.9e6<5e5&&ig>k) return at(T[ig]+1.); return k; };
      auto pol=[&](double te,const Pol&p,double sd){ int e=at(te); double x=toks(e),p0=P[e],end=min(dataEnd,te+p.mx*60); int kend=at(end); const int INF=1<<30;
        int ks=lo.first(e+1,(1+p.stop)*p0),kt=hi.first(e+1,-(1+p.tp)*p0); if(ks<0||ks>kend) ks=INF; if(kt<0||kt>kend) kt=INF; int k1=min(ks,kt);
        if(p.early>0){ double te2=te+p.early*60; if(te2<=end){ int ke=at(te2)+1,kn=hi.first(e+1,-(1+p.need)*p0); if((kn<0||kn>=ke)&&(ke<=k1)) return sell(out(te2),x)/.5-1; } }
        if(k1==INF) return sell(out(T[kend]),x)/.5-1;
        if(k1==ks) return sell(out(T[ks]+sd),x)/.5-1;
        double got=sell(out(T[kt]+sd),x*p.frac); if(p.frac>=1) return got/.5-1;
        double rest=x*(1-p.frac),pk=P[kt]; for(int k=kt+1;k<=kend;k++){ if(P[k]>pk) pk=P[k]; if(P[k]<=pk*(1-p.trail)||P[k]<=(1+p.stop)*p0) return (got+sell(out(T[k]+sd),rest))/.5-1; }
        return (got+sell(out(T[kend]),rest))/.5-1; };
      auto trail=[&](double te,double tr,double mx,double sd){ int e=at(te); double x=toks(e),pk=P[e]; int kend=at(min(dataEnd,te+mx)); for(int k=e+1;k<=kend;k++){ if(P[k]>pk) pk=P[k]; if(P[k]<=pk*(1-tr)) return sell(out(T[k]+sd),x)/.5-1; } return sell(out(T[kend]),x)/.5-1; };
      auto hold=[&](double te,double h){ int e=at(te); return sell(out(min(dataEnd,te+h)),toks(e))/.5-1; };
      int j=0,nh=0; double worst=1; int kw=0; double lastM=-1e18; LK.assign(U,nullptr); LD.assign(U,-1); stamp.assign(U,-1); stampS.assign(U,-1); bv.assign(U,0); int mark=0; double circ=0;
      vector<int> mono; size_t mh=0; // max of the last 60 s
      const double HMIN=1e-5*1e9; // 0.001% of supply counts as a holder
      for(auto&mm:M){ double t=mm.first; if(t<firstT||t<lastM+2) continue; int i0=at(t);
        for(;j<=i0;j++){ int u=wi[j]; double x=tok[a+j],s=sol[a+j]; bool was=bal[u]>HMIN; if(buy[a+j]){ bal[u]+=x;ct[u]+=s;bt[u]+=x;circ+=x; } else { double y=min(x,bal[u]); if(bal[u]>0) ct[u]*=1-y/bal[u]; bal[u]-=y; st[u]+=x; circ-=y; } bool is=bal[u]>HMIN; nh+=int(is)-int(was); NH[j]=nh;
          while(mono.size()>mh&&P[mono.back()]<=P[j]) mono.pop_back(); mono.push_back(j); while(T[mono[mh]]<T[j]-60) mh++; worst=min(worst,P[j]/P[mono[mh]]); }
        int k15=at(t-15),k60=at(t-60),k300=at(t-300),k900=at(t-900),k3600=at(t-3600); if(T[i0]<t-60||i0-k300<10||P[i0]*1e9<32) continue; if(t+30>dataEnd) continue;
        lastM=t; Row r; memset(&r,0,sizeof r); r.id=c;r.t=t;r.amm=amm[a+i0];r.kind=mm.second; float*X=r.x; double p=P[i0],q=Q[i0]; int f=0; auto L1=[](double v){ return (float)log1p(max(0.,v)); };
        X[f++]=L1(t-T[0]); X[f++]=log(p*1e9); X[f++]=r.amm; X[f++]=ig>=0&&ig<=i0?L1(t-T[ig]):-1; X[f++]=r.amm?1:(q-30)/85;
        for(int k:{k15,k60,k300,k900,k3600}) X[f++]=log(p/P[max(k,0)]);
        double pk=PK[i0]; int ia=int(lower_bound(PK.begin(),PK.begin()+i0+1,pk)-PK.begin()); X[f++]=p/pk; X[f++]=L1(t-T[ia]); X[f++]=log(p/P[0]); double mn=p; for(int k=max(ia,i0-20000);k<=i0;k++) mn=min(mn,P[k]); X[f++]=log(p/mn);
        for(int k:{k15,k60,k300,k3600}) X[f++]=L1(i0-k); for(int k:{k15,k60,k300,k3600}) X[f++]=L1(VS[i0+1]-VS[k+1]);
        for(int k:{k15,k60,k300,k3600}){ double v=VS[i0+1]-VS[k+1]; X[f++]=v>0?(VB[i0+1]-VB[k+1])/v:NAN; }
        for(int k:{k60,k300}){ double v=VS[i0+1]-VS[k+1],b=VB[i0+1]-VB[k+1]; X[f++]=(2*b-v)/q; }
        X[f++]=(i0-k60)*5./max(1,i0-k300); X[f++]=(i0-k300)*12./max(1,i0-k3600);
        // buyers of the last 5 min, newest first
        mark++; ub.clear(); buys.clear(); double bmax=0,bsum=0,wh=0,bigs=0; int u60=0,n60=0,n300=0,us=0,dust=0; for(int i=i0;i>k300;i--){ int u=wi[i]; if(buy[a+i]){ if(stamp[u]!=mark){ stamp[u]=mark; bv[u]=0; ub.push_back(u); if(i>k60) u60++; if(fb[u]>k300) n300++; if(fb[u]>k60) n60++; } bv[u]+=sol[a+i]; bmax=max(bmax,bv[u]); bsum+=sol[a+i]; if(sol[a+i]>=2) wh+=sol[a+i]; if(sol[a+i]<.02) dust++; buys.push_back(sol[a+i]); } else { if(stampS[u]!=mark){ stampS[u]=mark; us++; } bigs=max(bigs,(double)sol[a+i]); } }
        int nb=(int)buys.size(); X[f++]=L1(u60); X[f++]=L1(ub.size()); X[f++]=L1(n60); X[f++]=L1(n300); X[f++]=ub.size()?n300/(double)ub.size():NAN; X[f++]=bsum>0?bmax/bsum:NAN; X[f++]=nb?L1(bsum/nb):NAN; if(nb){ nth_element(buys.begin(),buys.begin()+nb/2,buys.end()); X[f++]=L1(buys[nb/2]); } else X[f++]=NAN; X[f++]=bsum>0?wh/bsum:NAN; X[f++]=nb?dust/(double)nb:NAN;
        X[f++]=sqrt(LG[i0+1]-LG[k300+1]); { double hh=0,wd=1; for(int k=max(0,k300+1);k<=i0;k++){ hh=max(hh,P[k]); wd=min(wd,P[k]/hh); } X[f++]=wd; } X[f++]=worst;
        X[f++]=L1(i0+1); X[f++]=L1(VS[i0+1]); { int ubt=0; for(int u=0;u<U;u++) if(fb[u]>=0&&fb[u]<=i0) ubt++; X[f++]=L1(ubt); }
        // holders
        tmp.clear(); double cst=0,val=0,in2=0,hk=0,hd=0,hw=0; int day=int(floor(t/DAY))-dd0; vector<pair<double,int>> H; H.reserve(nh+1);
        auto look=[&](int u)->const float*{ if(day<0||day>=nd||!wn[day]) return nullptr; if(LD[u]!=day){ LD[u]=day; const uint64_t*W=ww[day]; auto it=lower_bound(W,W+wn[day],UW[u]); LK[u]=(it!=W+wn[day]&&*it==UW[u])?wf[day]+KW*(it-W):nullptr; } return LK[u]; };
        int c7h=0; double hhi=0; for(int u=0;u<U;u++) if(bal[u]>HMIN){ H.push_back({bal[u],u}); cst+=ct[u]; val+=bal[u]*p; if(bal[u]*p>=2*ct[u]) in2+=bal[u]; const float*l=look(u); if(l){ hk+=bal[u]; if(l[5]>=.3f&&l[0]>=10) hd+=bal[u]; if(l[1]>=10&&l[2]>=.1f) hw+=bal[u]; if(l[4]>=.1f&&l[0]>=20) c7h++; } hhi+=bal[u]*bal[u]; }
        size_t kt=min<size_t>(10,H.size()); partial_sort(H.begin(),H.begin()+kt,H.end(),[](const pair<double,int>&x,const pair<double,int>&y){return x.first>y.first;}); double t1=0,t5=0,t10=0; for(size_t k=0;k<kt;k++){ if(k<1) t1+=H[k].first; if(k<5) t5+=H[k].first; t10+=H[k].first; }
        X[f++]=L1(nh); X[f++]=t1/1e9; X[f++]=t5/1e9; X[f++]=t10/1e9; X[f++]=circ/1e9; X[f++]=circ>0?hhi/(circ*circ):NAN;
        double db=(ud>=0?bal[ud]:0)+(up>=0&&up!=ud?bal[up]:0),dt=(ud>=0?bt[ud]:0)+(up>=0&&up!=ud?bt[up]:0),dsold=(ud>=0?st[ud]:0)+(up>=0&&up!=ud?st[up]:0); X[f++]=db/1e9; X[f++]=dt>0?min(1.,dsold/dt):NAN; X[f++]=dt/1e9;
        double bn=0,sn=0; for(int u=0;u<U;u++){ if(isB[u]) bn+=bal[u]; if(isS[u]) sn+=bal[u]; } X[f++]=bunL/1e9; X[f++]=bn/1e9; X[f++]=snpL/1e9; X[f++]=sn/1e9;
        { int k=0,h=0; for(int u:F20) if(fb[u]<=i0){ k++; if(bal[u]>=.5*bt[u]) h++; } X[f++]=k?h/(double)k:NAN; } X[f++]=cst>0?log(max(1e-3,val/cst)):NAN; X[f++]=circ>0?in2/circ:NAN;
        X[f++]=nh-(k60>=0?NH[k60]:0); X[f++]=nh-(k300>=0?NH[k300]:0); X[f++]=ub.size()?us/(double)ub.size():NAN; X[f++]=bigs/q;
        // who: buyers of the last 5 min (at most 300), top 10 holders, first 20 buyers, all holders by size
        auto who=[&](const vector<int>&v,size_t mxn,double*o){ int k=0,kn=0,bot=0,win=0,dmp=0,c7=0; double ln=0,sk=0,mxs=-1,roi=0,wr=0,ns=0; for(int u:v){ if(u==ud||u==up) continue; if((size_t)k>=mxn) break; k++; const float*l=look(u); if(!l) continue; kn++; ln+=log1p(l[0]); if(l[0]>=700) bot++; if(l[1]>=10&&l[2]>=.1f) win++; if(l[5]>=.3f&&l[0]>=10) dmp++; if(l[4]>=.1f&&l[0]>=20) c7++; sk+=l[4]; mxs=max(mxs,(double)l[4]); roi+=max(-1.f,min(2.f,l[2])); wr+=l[3]; ns+=l[6]; }
          double K=max(1,k),N=max(1,kn); o[0]=k?kn/K:NAN; o[1]=kn?ln/N:NAN; o[2]=k?bot/K:NAN; o[3]=k?win/K:NAN; o[4]=k?sk/K:NAN; o[5]=kn?mxs:NAN; o[6]=k?dmp/K:NAN; o[7]=kn?roi/N:NAN; o[8]=kn?wr/N:NAN; o[9]=kn?ns/N:NAN; o[10]=c7; };
        double o[11]; who(ub,300,o); for(int k=0;k<11;k++) X[f++]=o[k];
        { vector<int> v; for(size_t k=0;k<kt;k++) v.push_back(H[k].second); who(v,10,o); X[f++]=o[0]; X[f++]=o[4]; X[f++]=o[6]; } { vector<int> v; for(int u:F20) if(fb[u]<=i0) v.push_back(u); who(v,20,o); X[f++]=o[0]; X[f++]=o[4]; X[f++]=o[6]; }
        X[f++]=circ>0?hk/circ:NAN; X[f++]=circ>0?hd/circ:NAN; X[f++]=circ>0?hw/circ:NAN; X[f++]=c7h; if(f>NX) return (size_t)-1; static bool said=false; if(!said){ said=true; } for(;f<NX;f++) X[f]=NAN;
        for(int d=0;d<2;d++){ double te=ent(t+(d?10:3),d?10:3); float*y=d?r.y10:r.y3; if(te<0||te+1>dataEnd){ for(int k=0;k<NE;k++) y[k]=0; continue; } y[0]=pol(te,RUN,3);y[1]=pol(te,STD,3);y[2]=pol(te,QCK,3);y[3]=pol(te,LET,3); static const double HL[7]={30,60,120,300,600,1800,7200}; for(int k=0;k<7;k++) y[4+k]=hold(te,HL[k]); y[11]=pol(te,SCP,3); y[12]=trail(te,.20,3600,3); y[13]=pol(te,DBL,3); }
        { int e=at(t+3),k4=at(t+3+4*3600); double mx=0; for(int i=e;i<=k4&&i<e+20000;i++) mx=max(mx,P[i]); r.peak4h=mx/P[e]; int s=lo.first(e+1,.4*P[e]); r.crash=s>=0&&s<m?T[s]-t:-1; }
        OUT.push_back(r); }
    }
    a=z; }
  return OUT.size(); }
}
