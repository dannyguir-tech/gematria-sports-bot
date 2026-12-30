// Filters, new try. Works the same on real trades (practice) and on rebuilt trades (November 2026).
// Everything is measured at the END of a slot; the order inside a slot is never used.
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <thread>
using namespace std; typedef long long ll;
static const double K=32.19e24, SPS=2.37, V00=1073e12, VOUT=279.9e12, Q0=84.99, B0=206.9e6;
static double GF=.98, FEE=.0125, SLIP=.005, TIP=.001, SIZE=.5;
static const int NF_=12; static const double F_[NF_]={1.0125,1.0125/.99,1.0,1.0125/.995,1.0095,1.0095/.99,1.0125/1.01,1.0125*1.01,1.0125*1.005,1.0125*1.001,1.0125/.991,1.0125/.9905}; static const double W_[NF_]={.36,.30,.035,.02,.02,.02,.02,.025,.02,.01,.01,.01};
static double rnd(ll x,ll v,double nst){ if(v-x<=279000000000000LL||x<=0||v>1090000000000000LL) return 0; double nn=(K/(double)(v-x)-K/(double)v)/1e6,best=0;
  for(int k=0;k<NF_;k++){ double g=nn*F_[k]; if(g<.9) continue; double tol=max(3e-7*g,6e-5),r1=nearbyint(g); if(fabs(g-r1)>tol||r1<1) continue; int s=0; ll q=(ll)r1; if(q%100==0) s=2; else if(q%10==0) s=1; double st=s==2?100:s==1?10:1,p0=2*tol/st*nst*NF_,pr=W_[k]*(s==2?.5:s==1?.28:.22); best=max(best,log(max(1e-9,pr/min(1.,p0)+.45))); }
  return best; }
enum{NX=108,TC=9,NH=7,NP=7,NE=NH+NP};   // exits: hold 15,30,60,120,300,600,1800 s ; policies
static const double HL[NH]={15,30,60,120,300,600,1800};
struct Pol{ double stop,tp,frac,trail,early,need,mx; };
static const Pol PO[NP]={{-.25,.40,.5,.25,3600,.15,3600},{-.20,.30,.7,.15,2700,.10,3600},{-.15,.25,1,0,0,0,900},{-.10,.15,1,0,0,0,300},{-.30,1.0,1,0,0,0,1800},{-.20,99,1,0,0,0,300},{-.99,.50,1,0,0,0,600}};
#pragma pack(push,1)
struct Row{ int32_t id,slot,t; uint8_t kind; float x[NX],y3[NE],y10[NE],pk; int32_t gin; };
#pragma pack(pop)
static vector<Row> OUT;
static const double AGES[]={10,15,20,30,40,50,60,75,90,105,120,150,180,210,240,300,360,420,480,600,720,900,1200,1500,1800,2100,2400,2700,2900};
static const double LEV[]={35,40,45,50,60,70,80,95,110,130,150,175,200,230,260,300,340};
extern "C" {
size_t rowsize(){return sizeof(Row);} void* rows(){return OUT.data();}
void conf(double gf,double fee,double slip,double tip,double size){ GF=gf;FEE=fee;SLIP=slip;TIP=tip;SIZE=size; }
// practice trades: put v (tokens left) on the slot grid. in: sorted by id,slot,(any order); vrep = reported v after the trade; s0 not needed
void prep(ll n,const int32_t*id,const int32_t*slot,const uint8_t*buy,const int64_t*x,const int64_t*vrep,int64_t*v){ for(ll a=0;a<n;){ ll z=a; ll pv=(ll)V00; while(z<n&&id[z]==id[a]){ ll y=z; ll net=0; while(y<n&&id[y]==id[a]&&slot[y]==slot[z]){ net+=buy[y]?-x[y]:x[y]; y++; } ll pred=pv+net,bst=vrep[z]; for(ll i=z;i<y;i++) if(llabs(vrep[i]-pred)<llabs(bst-pred)) bst=vrep[i]; ll end=llabs(bst-pred)<=2000000?pred:bst; ll c=end-net; for(ll i=z;i<y;i++){ c+=buy[i]?-x[i]:x[i]; v[i]=c; } pv=end; z=y; } a=z; } }
// table: wallets sorted, 8 floats: n, roi, wr, dump, hold(log s), early, size(SOL per coin), days
size_t run(ll n,const int32_t*id,const int32_t*slot,const int32_t*ts,const uint8_t*buy,const uint64_t*w,const uint64_t*kw,const int64_t*x,const int64_t*v,const float*sol,
   const int32_t*s0,const uint64_t*dev,const int32_t*gs,ll nw,const uint64_t*tw,const float*tf,int endslots,int th){
  vector<ll> S; for(ll i=0;i<n;i++) if(!i||id[i]!=id[i-1]) S.push_back(i); S.push_back(n); ll nc=S.size()-1; vector<vector<Row>> R(th); vector<ll> cut(th+1); for(int k=0;k<=th;k++) cut[k]=lower_bound(S.begin(),S.end(),n*k/th)-S.begin(); cut[th]=nc;
  auto work=[&](int kk){ vector<Row>&out=R[kk]; vector<int> T,E,CB; vector<double> P,PK,VS,VB,LG; vector<pair<uint64_t,int>> G; vector<int> wi,fb,ub,st1,st2; vector<double> bal,ct,bt,so,bv,buys,tmp; vector<const float*> LK;
    for(ll q=cut[kk];q<cut[kk+1];q++){ ll a=S[q],z=S[q+1]; int m=(int)(z-a); if(m<12) continue; int c=id[a],base=s0[c],g=gs[c]; int lastslot=base+endslots;
      // slot grid
      T.resize(m); vector<double>&Pv=P; Pv.resize(m); for(int i=0;i<m;i++) T[i]=slot[a+i]-base; vector<double> Ve(m); for(int i=m-1;i>=0;i--) Ve[i]=(i+1<m&&T[i+1]==T[i])?Ve[i+1]:(double)v[a+i];
      for(int i=0;i<m;i++){ double y=min(max(Ve[i],279.9e12),1.09e15); Ve[i]=y; Pv[i]=K/(y*y)*1e6; }     // MC in SOL
      int GI=g>0?g-base:1<<30;                                                                          // slot of leaving the curve
      VS.assign(m+1,0);VB.assign(m+1,0);LG.assign(m+1,0); for(int i=0;i<m;i++){ VS[i+1]=VS[i]+sol[a+i]; VB[i+1]=VB[i]+(buy[a+i]?sol[a+i]:0); double l=i?log(Pv[i]/Pv[i-1]):0; LG[i+1]=LG[i]+l*l; }
      PK.resize(m); PK[0]=Pv[0]; for(int i=1;i<m;i++) PK[i]=max(PK[i-1],Pv[i]);
      auto at=[&](int s){ return int(upper_bound(T.begin(),T.end(),s)-T.begin())-1; };
      G.clear(); for(int i=0;i<m;i++) G.push_back({w[a+i],i}); sort(G.begin(),G.end()); wi.resize(m); fb.clear(); LK.clear(); vector<uint64_t> UW; for(size_t y=0;y<G.size();){ size_t h=y; int u=(int)UW.size(),f=-1; uint64_t kk2=0; while(h<G.size()&&G[h].first==G[y].first){ int i=G[h].second; wi[i]=u; if(f<0&&buy[a+i]) f=i; if(buy[a+i]&&kw[a+i]) kk2=kw[a+i]; h++; } UW.push_back(G[y].first); fb.push_back(f); const float*l=nullptr; if(kk2&&nw){ auto it=lower_bound(tw,tw+nw,kk2); if(it!=tw+nw&&*it==kk2) l=tf+TC*(it-tw); } LK.push_back(l); y=h; }
      int U=(int)UW.size(),ud=-1; { auto it=lower_bound(UW.begin(),UW.end(),dev[c]); if(it!=UW.end()&&*it==dev[c]) ud=int(it-UW.begin()); }
      bal.assign(U,0);ct.assign(U,0);bt.assign(U,0);so.assign(U,0);bv.assign(U,0);st1.assign(U,-1);st2.assign(U,-1); vector<int> NHv(m,0);
      vector<uint8_t> isB(U,0),isS(U,0); double bunL=0,snpL=0; int nB=0; for(int i=0;i<m&&T[i]<=24;i++) if(buy[a+i]&&wi[i]!=ud){ if(T[i]<=1){ if(!isB[wi[i]]) nB++; isB[wi[i]]=1; bunL+=x[a+i]; } isS[wi[i]]=1; }
      vector<int> F20; { vector<uint8_t> seen(U,0); for(int i=0;i<m&&F20.size()<20;i++) if(buy[a+i]&&!seen[wi[i]]&&wi[i]!=ud){ seen[wi[i]]=1; F20.push_back(wi[i]); } }
      vector<uint8_t> rn(m,0); { for(int i=0;i<m;i++) if(buy[a+i]&&rnd(x[a+i],v[a+i]+x[a+i],1)>1.5) rn[i]=1; }
      vector<pair<int,int>> M; for(double y:AGES) M.push_back({(int)lround(y*SPS),0}); { size_t l=0; const size_t nl=sizeof(LEV)/sizeof(LEV[0]); int i0=at(1); if(i0<0) i0=0; while(l<nl&&LEV[l]<=Pv[i0]) l++; for(int i=i0+1;i<m&&l<nl;i++) if(Pv[i]>=LEV[l]){ while(l<nl&&Pv[i]>=LEV[l]) l++; M.push_back({T[i],1}); } } sort(M.begin(),M.end());
      auto toks=[&](int e){ double B=Ve[e]/1e6,Q=K/Ve[e]/1e9,pay=(SIZE-TIP)*(1-FEE); return B*pay/(Q+pay)*(1-SLIP); };
      auto fits=[&](int e){ double B=Ve[e]/1e6; return B-279.9e6>1.05*toks(e); };
      auto sell=[&](int s,double k){ if(s>=GI) return Q0*k/(B0+k)*(1-FEE)*(1-SLIP)*GF-TIP; int e=at(s); double B=Ve[e]/1e6,Q=K/Ve[e]/1e9; return Q*k/(B+k)*(1-FEE)*(1-SLIP)-TIP; };
      const int LAG=7; int j=0,nh=0,lastM=-100,mark=0; double circ=0,worst=1; vector<int> mono; size_t mh=0; const double HMIN=1e4*1e6;
      for(auto&mm:M){ int s=mm.first; if(s<lastM+5||s>=GI||s+24+36>endslots) continue; int i0=at(s); if(i0<11||T[i0]<s-70) { if(i0<11) continue; }
        for(;j<=i0;j++){ int u=wi[j]; double xx=x[a+j],ss=sol[a+j]; bool was=bal[u]>HMIN; if(buy[a+j]){ bal[u]+=xx;ct[u]+=ss;bt[u]+=xx;circ+=xx; } else { double y=min(xx,bal[u]); if(bal[u]>0) ct[u]*=1-y/bal[u]; bal[u]-=y; so[u]+=xx; circ-=y; } bool is=bal[u]>HMIN; nh+=int(is)-int(was); NHv[j]=nh; while(mono.size()>mh&&Pv[mono.back()]<=Pv[j]) mono.pop_back(); mono.push_back(j); while(T[mono[mh]]<T[j]-142) mh++; worst=min(worst,Pv[j]/Pv[mono[mh]]); }
        if(T[i0]<s-70||Pv[i0]<30.5) continue; int k15=at(s-36),k60=at(s-142),k300=at(s-711),k30=at(s-71); if(i0-k300<8) continue; lastM=s; Row r; memset(&r,0,sizeof r); r.id=c;r.slot=s;r.t=ts[a+i0];r.kind=mm.second; r.gin=GI<(1<<30)?GI-s:-1; float*X=r.x; int f=0; auto L1=[](double y){ return (float)log1p(max(0.,y)); }; double p=Pv[i0],qv=K/Ve[i0]/1e9; double age=s/SPS;
        X[f++]=L1(age); X[f++]=log(p); X[f++]=(qv-30)/85; for(int k:{k15,k60,k300}) X[f++]=log(p/(k<0?Pv[0]:Pv[k])); double pk=PK[i0]; int ia=int(lower_bound(PK.begin(),PK.begin()+i0+1,pk)-PK.begin()); X[f++]=p/pk; X[f++]=L1((s-T[ia])/SPS); X[f++]=log(p/27.96); double mn=p; for(int k=ia;k<=i0;k++) mn=min(mn,Pv[k]); X[f++]=log(p/mn); X[f++]=log(p/Pv[max(0,at(1))]);
        for(int k:{k15,k60,k300}) X[f++]=L1(i0-k); X[f++]=L1(i0+1); for(int k:{k15,k60,k300}) X[f++]=L1(VS[i0+1]-VS[k+1]); X[f++]=L1(VS[i0+1]); for(int k:{k15,k60,k300}){ double y=VS[i0+1]-VS[k+1]; X[f++]=y>0?(VB[i0+1]-VB[k+1])/y:NAN; } for(int k:{k15,k60,k300}){ double y=VS[i0+1]-VS[k+1],b=VB[i0+1]-VB[k+1]; X[f++]=(2*b-y)/qv; } X[f++]=(i0-k60)*5./max(1,i0-k300); X[f++]=(i0-k15)*4./max(1,i0-k60);
        // 24 so far
        mark++; ub.clear(); buys.clear(); tmp.clear(); double bmax=0,bsum=0,wh=0,bigs=0; int u60=0,n60=0,n300=0,us=0,dust=0,r60=0,b60=0,r300=0; int us60=0; vector<int> sb; for(int i=i0;i>k300;i--){ int u=wi[i]; double y=sol[a+i]; if(buy[a+i]){ if(st1[u]!=mark){ st1[u]=mark; bv[u]=0; ub.push_back(u); if(i>k60) u60++; if(fb[u]>k300) n300++; if(fb[u]>k60) n60++; } bv[u]+=y; bmax=max(bmax,bv[u]); bsum+=y; if(y>=2) wh+=y; if(y<.02) dust++; buys.push_back(y); r300+=rn[i]; if(i>k60){ b60++; r60+=rn[i]; sb.push_back(T[i]); } } else { if(st2[u]!=mark){ st2[u]=mark; us++; if(i>k60) us60++; } bigs=max(bigs,y); } }
        int nb=(int)buys.size(); X[f++]=L1(u60); X[f++]=L1(ub.size()); X[f++]=L1(n60); X[f++]=L1(n300); X[f++]=ub.size()?n300/(double)ub.size():NAN; X[f++]=bsum>0?bmax/bsum:NAN; X[f++]=nb?L1(bsum/nb):NAN; double med=NAN; if(nb){ nth_element(buys.begin(),buys.begin()+nb/2,buys.end()); med=buys[nb/2]; } X[f++]=nb?L1(med):NAN; X[f++]=bsum>0?wh/bsum:NAN; X[f++]=nb?dust/(double)nb:NAN;
        { int sm=0; for(double y:buys) if(fabs(y-med)<=.02*med) sm++; X[f++]=nb?sm/(double)nb:NAN; int bu=0; for(size_t y=0;y<sb.size();){ size_t h=y; while(h<sb.size()&&sb[h]==sb[y]) h++; if(h-y>=3) bu+=int(h-y); y=h; } X[f++]=sb.size()?bu/(double)sb.size():NAN; }
        X[f++]=b60?r60/(double)b60:NAN; X[f++]=nb?r300/(double)nb:NAN; X[f++]=L1(r60); X[f++]=L1(r300);
        // 40
        X[f++]=sqrt(LG[i0+1]-LG[k300+1]); { double hh=0,wd=1; for(int k=max(0,k300+1);k<=i0;k++){ hh=max(hh,Pv[k]); wd=min(wd,Pv[k]/hh); } X[f++]=wd; } X[f++]=worst; { int ubt=0; for(int u=0;u<U;u++) if(fb[u]>=0&&fb[u]<=i0) ubt++; X[f++]=L1(ubt); }
        vector<pair<double,int>> H; double cst=0,val=0,in2=0,hk=0,hd=0,hw=0,hf=0,hhi=0; for(int u=0;u<U;u++) if(bal[u]>HMIN){ H.push_back({bal[u],u}); cst+=ct[u]; double vl=bal[u]/1e15*p; val+=vl; if(vl>=2*ct[u]) in2+=bal[u]; hhi+=bal[u]*bal[u]; const float*l=LK[u]; if(l){ hk+=bal[u]; if(l[3]>=.5f&&l[0]>=5) hd+=bal[u]; if(l[0]>=5&&l[1]>=.1f) hw+=bal[u]; if(l[4]<=2.5f) hf+=bal[u]; } }
        size_t kt=min<size_t>(10,H.size()); partial_sort(H.begin(),H.begin()+kt,H.end(),[](const pair<double,int>&y,const pair<double,int>&h){return y.first>h.first;}); double t1=0,t5=0,t10=0; for(size_t k=0;k<kt;k++){ if(k<1) t1+=H[k].first; if(k<5) t5+=H[k].first; t10+=H[k].first; }
        X[f++]=L1(nh); X[f++]=t1/1e15; X[f++]=t5/1e15; X[f++]=t10/1e15; X[f++]=circ/1e15; X[f++]=circ>0?hhi/(circ*circ):NAN; X[f++]=(ud>=0?bal[ud]:0)/1e15; X[f++]=ud>=0&&bt[ud]>0?min(1.,so[ud]/bt[ud]):NAN; X[f++]=(ud>=0?bt[ud]:0)/1e15;
        { double bn=0,sn=0; for(int u=0;u<U;u++){ if(isB[u]) bn+=bal[u]; if(isS[u]) sn+=bal[u]; } snpL=0; for(int i=0;i<=i0&&T[i]<=24;i++) if(buy[a+i]&&wi[i]!=ud) snpL+=x[a+i]; X[f++]=bunL/1e15; X[f++]=bn/1e15; X[f++]=snpL/1e15; X[f++]=sn/1e15; X[f++]=nB; }
        { int k=0,h=0; for(int u:F20) if(fb[u]<=i0){ k++; if(bal[u]>=.5*bt[u]) h++; } X[f++]=k?h/(double)k:NAN; } X[f++]=cst>0?log(max(1e-3,val/cst)):NAN; X[f++]=circ>0?in2/circ:NAN; X[f++]=nh-(k60>=0?NHv[k60]:0); X[f++]=nh-(k300>=0?NHv[k300]:0); X[f++]=ub.size()?us/(double)ub.size():NAN; X[f++]=u60?us60/(double)u60:NAN; X[f++]=bigs/qv;
        // 66: who is buying (last 5 min), who holds, who came first. table: n roi wr dump hold early size days
        auto who=[&](const vector<int>&vv,size_t mxn,double*o){ int k=0,kn=0,bot=0,win=0,dmp=0,ear=0; double ln=0,roi=0,wr=0,ho=0,sz=0; for(int u:vv){ if(u==ud) continue; if((size_t)k>=mxn) break; k++; const float*l=LK[u]; if(!l) continue; kn++; ln+=log1p(l[0]); if(l[0]>=100) bot++; if(l[0]>=5&&l[1]>=.1f) win++; if(l[3]>=.5f&&l[0]>=5) dmp++; if(l[5]>=.5f&&l[0]>=5) ear++; roi+=max(-1.f,min(1.f,l[1])); wr+=l[2]; ho+=l[4]; sz+=l[6]; } double A=max(1,k),N=max(1,kn); o[0]=k?kn/A:NAN;o[1]=kn?ln/N:NAN;o[2]=k?bot/A:NAN;o[3]=k?win/A:NAN;o[4]=k?dmp/A:NAN;o[5]=k?ear/A:NAN;o[6]=kn?roi/N:NAN;o[7]=kn?wr/N:NAN;o[8]=kn?ho/N:NAN;o[9]=kn?sz/N:NAN; };
        double o[10]; who(ub,300,o); for(int k=0;k<10;k++) X[f++]=o[k]; { vector<int> vv; for(size_t k=0;k<kt;k++) vv.push_back(H[k].second); who(vv,10,o); for(int k:{0,1,3,4,6}) X[f++]=o[k]; } { vector<int> vv; for(int u:F20) if(fb[u]<=i0) vv.push_back(u); who(vv,20,o); for(int k:{0,3,4,6}) X[f++]=o[k]; }
        X[f++]=circ>0?hk/circ:NAN; X[f++]=circ>0?hd/circ:NAN; X[f++]=circ>0?hw/circ:NAN; X[f++]=circ>0?hf/circ:NAN; { const float*l=ud>=0?LK[ud]:nullptr; X[f++]=l?L1(l[0]):-1; X[f++]=l?l[1]:NAN; }
        { auto sk=[&](const vector<int>&vv,size_t mxn,double*o){ int k=0,g=0; double a1=0,mx=-1,sm=0; for(int u:vv){ if(u==ud) continue; if((size_t)k>=mxn) break; k++; const float*l=LK[u]; double q=l?l[8]:0; a1+=q; mx=max(mx,q); if(q>0) { g++; sm+=q; } } o[0]=k?a1/k:NAN; o[1]=k?mx:NAN; o[2]=k?g/(double)k:NAN; o[3]=sm; }; double o4[4]; sk(ub,300,o4); X[f++]=o4[0];X[f++]=o4[1];X[f++]=o4[2];X[f++]=o4[3]; { vector<int> vv; for(size_t k=0;k<kt;k++) vv.push_back(H[k].second); sk(vv,10,o4); X[f++]=o4[0];X[f++]=o4[2]; } { vector<int> vv; for(int u:F20) if(fb[u]<=i0) vv.push_back(u); sk(vv,20,o4); X[f++]=o4[0];X[f++]=o4[2]; } double hs=0; for(auto&q:H){ const float*l=LK[q.second]; if(l) hs+=q.first*l[8]; } X[f++]=circ>0?hs/circ:NAN; double w60=0,s60=0; for(int i=i0;i>k60;i--) if(buy[a+i]){ const float*l=LK[wi[i]]; w60+=sol[a+i]; if(l) s60+=sol[a+i]*l[8]; } X[f++]=w60>0?s60/w60:NAN; }
        if(f>NX){ return; } for(;f<NX;f++) X[f]=NAN;
        for(int d=0;d<2;d++){ float*y=d?r.y10:r.y3; int es=s+(d?24:7); if(es>=GI){ for(int k=0;k<NE;k++) y[k]=0; continue; } int e=at(es); if(!fits(e)){ for(int k=0;k<NE;k++) y[k]=0; continue; } double tk=toks(e),pe=Pv[e];
          for(int k=0;k<NH;k++){ int xs=es+(int)lround(HL[k]*SPS); if(GI<=xs) xs=GI+LAG; if(xs>endslots) y[k]=NAN; else y[k]=sell(xs,tk)/SIZE-1; }
          for(int k=0;k<NP;k++){ const Pol&o=PO[k]; int es2=es+(int)(o.mx*SPS); bool cutd=es2>endslots; if(cutd) es2=endslots; double got=0,rest=tk,pkp=pe; bool half=false; int xs=-1; int i=e+1; for(;i<m&&T[i]<=es2&&T[i]<GI;i++){ if(i+1<m&&T[i+1]==T[i]) continue; double pr=Pv[i]; if(!half){ if(pr<=(1+o.stop)*pe){ xs=T[i]+LAG; break; } if(pr>=(1+o.tp)*pe){ if(o.frac>=1){ xs=T[i]+LAG; break; } got=sell(min(T[i]+LAG,endslots),tk*o.frac); rest=tk*(1-o.frac); half=true; pkp=pr; continue; } if(o.early>0&&T[i]>es+o.early*SPS){ bool ok=false; for(int h=e+1;h<=i;h++) if(Pv[h]>=(1+o.need)*pe){ ok=true; break; } if(!ok){ xs=T[i]+LAG; break; } } } else { pkp=max(pkp,pr); if(pr<=pkp*(1-o.trail)||pr<=(1+o.stop)*pe){ xs=T[i]+LAG; break; } } }
            if(xs<0){ if(GI<=es2) xs=GI+LAG; else if(cutd&&NH&&o.mx>900){ xs=endslots; } else xs=es2; } xs=min(xs,endslots); if(GI<=xs&&xs<GI+LAG) xs=GI+LAG; y[NH+k]=(got+sell(xs,rest))/SIZE-1; } }
        { int e=at(s+7),k4=at(min(endslots,s+7+(int)(1800*SPS))); double mx=0; for(int i=e;i<=k4;i++) mx=max(mx,Pv[i]); r.pk=mx/Pv[e]; }
        out.push_back(r); }
    } };
  vector<thread> W; for(int k=0;k<th;k++) W.emplace_back(work,k); for(auto&t:W) t.join(); OUT.clear(); for(auto&y:R) OUT.insert(OUT.end(),y.begin(),y.end()); return OUT.size(); }
// wallet results of one day, from pairs (wallet, coin) with at least one sell in the first hour. arrays sorted by coin,slot; wk = wallet id (0 unknown)
// result of a copier for every account's first buy in a coin: buys 7 slots later, sells 5 min later (or 3 s after the coin left the curve). NAN = not a first buy
void copyres(ll n,const int32_t*id,const int32_t*slot,const uint8_t*buy,const uint64_t*acc,const int64_t*v,const int32_t*s0,const int32_t*gs,int endslots,float*o){
  vector<int> T; vector<double> Ve; vector<pair<uint64_t,int>> G; for(ll a=0;a<n;){ ll z=a; while(z<n&&id[z]==id[a]) z++; int m=(int)(z-a),base=s0[id[a]],g=gs[id[a]],GI=g>0?g-base:1<<30; T.resize(m);Ve.resize(m);G.clear(); for(int i=0;i<m;i++){ T[i]=slot[a+i]-base; o[a+i]=NAN; } for(int i=m-1;i>=0;i--) Ve[i]=(i+1<m&&T[i+1]==T[i])?Ve[i+1]:min(max((double)v[a+i],279.9e12),1.09e15);
    for(int i=0;i<m;i++) if(buy[a+i]) G.push_back({acc[a+i],i}); sort(G.begin(),G.end()); auto at=[&](int s){ return int(upper_bound(T.begin(),T.end(),s)-T.begin())-1; };
    for(size_t y=0;y<G.size();y++) if(!y||G[y].first!=G[y-1].first){ int i=G[y].second,es=T[i]+7; if(es>=GI) continue; int e=at(es); double B=Ve[e]/1e6,Q=K/Ve[e]/1e9,pay=(SIZE-TIP)*(1-FEE),tk=B*pay/(Q+pay)*(1-SLIP); if(B-279.9e6<=1.05*tk) continue; int xs=es+711; if(xs>endslots) continue; double r; if(GI<=xs) r=Q0*tk/(B0+tk)*(1-FEE)*(1-SLIP)*GF-TIP; else { int q=at(xs); double b=Ve[q]/1e6,qq=K/Ve[q]/1e9; r=qq*tk/(b+tk)*(1-FEE)*(1-SLIP)-TIP; } o[a+i]=(float)min(1.,r/SIZE-1); }
    a=z; } }
size_t wtab(ll n,const int32_t*id,const int32_t*slot,const uint8_t*buy,const uint64_t*acc,const uint64_t*wk,const int64_t*x,const float*sol,const int32_t*s0,const float*cr,uint64_t*ow,float*of,size_t mx){
  struct Q{ uint64_t w; float in,out,win,dump,hold,early,cs; }; vector<Q> A; vector<pair<uint64_t,ll>> G; for(ll a=0;a<n;){ ll z=a; while(z<n&&id[z]==id[a]) z++; G.clear(); for(ll i=a;i<z;i++) G.push_back({acc[i],i}); sort(G.begin(),G.end()); for(size_t y=0;y<G.size();){ size_t h=y; uint64_t wkk=0; double in=0,out=0,bx=0,sx=0,sx60=0; int f=-1,fs=-1; float cc=0; while(h<G.size()&&G[h].first==G[y].first){ ll i=G[h].second; if(wk[i]) wkk=wk[i]; if(buy[i]){ if(f<0) f=slot[i]; if(cr[i]==cr[i]) cc=cr[i]; in+=sol[i]; bx+=x[i]; } else { if(fs<0) fs=slot[i]; out+=sol[i]; sx+=x[i]; if(f>=0&&slot[i]-f<=142) sx60+=x[i]; } h++; } y=h; if(!wkk||f<0||fs<0||in<=0) continue; double sh=min(1.,sx/bx); Q q; q.w=wkk; q.in=in*sh; q.out=out; q.win=out>in*sh*1.02; q.dump=sx60>=.5*bx; q.hold=log1p(max(0,fs-f)/SPS); q.early=f-s0[id[a]]<=24; q.cs=cc; A.push_back(q); } a=z; }
  sort(A.begin(),A.end(),[](const Q&p,const Q&q){return p.w<q.w;}); size_t k=0; for(size_t y=0;y<A.size();){ size_t h=y; double in=0,out=0,wi=0,d=0,ho=0,e=0,cs=0; while(h<A.size()&&A[h].w==A[y].w){ in+=A[h].in;out+=A[h].out;wi+=A[h].win;d+=A[h].dump;ho+=A[h].hold;e+=A[h].early;cs+=A[h].cs;h++; } if(k>=mx) return k; float N=float(h-y); ow[k]=A[y].w; float*o=of+TC*k; o[0]=N;o[1]=in;o[2]=out;o[3]=wi;o[4]=d;o[5]=ho;o[6]=e;o[7]=1;o[8]=cs; k++; y=h; } return k; }
}
