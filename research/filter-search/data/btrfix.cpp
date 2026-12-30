// token movements of one day -> trades; failed transactions (the archive holds them too) are found and marked.
// 1) every account's own ledger: what it sold must equal what it bought. 2) most buys use a round amount of SOL, which only fits the true number of tokens left.
#include <cstdint>
#include <cmath>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <thread>
#include <cstring>
using namespace std; typedef long long ll;
#pragma pack(push,1)
struct T{ int32_t id,slot,t; uint8_t amm,buy,fake,anch; uint64_t ac,wa; int64_t x,v; float pf,sol; };   // x tokens*1e6, v tokens left after the trade, pf prior, sol SOL without fees (curve only)
struct C{ int32_t id,s0,t0; uint64_t curve,pda,pool,dev,devw; int32_t mints,nt,ng,tg,bad,nbuy,nround,nfake; int64_t devx; int32_t hop; };
#pragma pack(pop)
static vector<T> O; static vector<C> CC; static const double K=32.19e24; static const ll V0=1073000000000000LL, POOL=206900000000000LL;
// SOL that reached the curve * mark-up = the amount somebody typed in. Mark-ups measured on Aug 12 trades.
static const int NF=12; static const double F[NF]={1.0125,1.0125/.99,1.0,1.0125/.995,1.0095,1.0095/.99,1.0125/1.01,1.0125*1.01,1.0125*1.005,1.0125*1.001,1.0125/.991,1.0125/.9905}; static const double W[NF]={.36,.30,.035,.02,.02,.02,.02,.025,.02,.01,.01,.01};
static const double NICE[]={1,1.1,1.2,1.25,1.3,1.4,1.5,1.6,1.75,1.8,2,2.2,2.25,2.5,2.75,3,3.3,3.5,4,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,9.9};
static inline double nsol(ll x,ll v){ return K/(double)(v-x)-K/(double)v; }
// log likelihood ratio (round amount against chance); nst = how many states are tried for this trade
static inline double rnd(ll x,ll v,double nst){ if(v-x<=279000000000000LL||x<=0||v>1090000000000000LL) return 0; double nn=nsol(x,v)/1e6,best=0;
  for(int k=0;k<NF;k++){ double g=nn*F[k]; if(g<.9) continue; double tol=max(3e-7*g,6e-5),r1=nearbyint(g); if(fabs(g-r1)>tol||r1<1) continue; int s=0; ll q=(ll)r1; if(q%100==0) s=2; else if(q%10==0) s=1; double st=s==2?100:s==1?10:1,p0=2*tol/st*nst*NF,pr=W[k]*(s==2?.5:s==1?.28:.22); best=max(best,log(max(1e-9,pr/min(1.,p0)+.45))); }
  return best; }

static void decode(T*U,int m,bool pool,ll endv){
      // the curve: true tokens left = running sum + offset. The offset jumps where a failed trade was counted or a real one is missing. Round amounts vote for it.
      { 
        struct S1{int i0,i1;ll v;}; vector<S1> sl; ll v=V0; for(int i=0;i<m;){ if(U[i].amm){ i++; continue; } int j=i; ll d=0; while(j<m&&!U[j].amm&&U[j].slot==U[i].slot){ if(!U[j].fake) d+=U[j].buy?-U[j].x:U[j].x; j++; } sl.push_back({i,j,v}); v+=d; i=j; }
        struct Q{int s,i,ns;ll st[8];}; vector<Q> bu; for(int s=0;s<(int)sl.size();s++){ int R[5],r=0; for(int i=sl[s].i0;i<sl[s].i1&&r<5;i++) if(!U[i].fake) R[r++]=i; if(r>4||r==0) { if(r>4){ int cnt=0; for(int i=sl[s].i0;i<sl[s].i1;i++) if(!U[i].fake&&U[i].buy&&cnt<3){ Q q; q.s=s;q.i=i;q.ns=1;q.st[0]=sl[s].v; bu.push_back(q); cnt++; } } continue; }
          for(int y=0;y<r;y++) if(U[R[y]].buy){ Q q; q.s=s;q.i=R[y];q.ns=0; for(int u=0;u<(1<<(r-1));u++){ ll vv=sl[s].v; int bit=0; for(int o=0;o<r;o++) if(o!=y){ if(u>>bit&1) vv+=U[R[o]].buy?-U[R[o]].x:U[R[o]].x; bit++; } q.st[q.ns++]=vv; } bu.push_back(q); } }
        int nb=(int)bu.size(); ll vend=v; vector<ll> D; D.push_back(0); if(pool) D.push_back(endv-vend);
        if(nb>=3){ // is the plain sum enough? then no search
          int ok=0; for(auto&q:bu){ double g=0; for(int u=0;u<q.ns;u++) g=max(g,rnd(U[q.i].x,q.st[u],q.ns)); if(g>2) ok++; } int run=0,mxr=0; for(auto&q:bu){ double g=0; for(int u=0;u<q.ns;u++) g=max(g,rnd(U[q.i].x,q.st[u],q.ns)); if(g>2) run=0; else mxr=max(mxr,++run); }
          if(mxr>=5||(pool&&llabs(D[1])>3000000)){
            struct V{ll d;int b;}; vector<V> vo; for(int b1=0;b1<nb;b1++){ const Q&q=bu[b1]; ll x=U[q.i].x; for(int u=0;u<q.ns;u++){ if(q.st[u]-x<250000000000000LL) continue; double nn=nsol(x,q.st[u])/1e9; if(!(nn>.004)) continue; for(int k=0;k<4;k++){ double g=nn*F[k],lo=g*.6,hi=g*1.6; double dec=pow(10,floor(log10(lo))); for(int w=0;w<2;w++,dec*=10) for(double z0:NICE){ double G=z0*dec; if(G<lo||G>hi) continue; double s1=G/F[k]*1e9; double xx=(double)x,vt=(xx+sqrt(xx*xx+4*K*xx/s1))/2; ll d=(ll)(vt-(double)q.st[u]); if(vt>1.0731e15||vt-xx<2.798e14) continue; vo.push_back({d,b1}); } } } }
            sort(vo.begin(),vo.end(),[](const V&x,const V&y){return x.d<y.d;}); vector<pair<int,ll>> cl; size_t i=0; const ll tol=60000000LL; // 60 tokens
            while(i<vo.size()){ size_t j=i; int cnt=0,lb=-1; vector<int> bs; while(j<vo.size()&&vo[j].d-vo[i].d<=tol) bs.push_back(vo[j++].b); sort(bs.begin(),bs.end()); bs.erase(unique(bs.begin(),bs.end()),bs.end()); // votes close in time count
              int bestw=0; for(size_t a1=0,b1=0;b1<bs.size();b1++){ while(bs[b1]-bs[a1]>60) a1++; bestw=max(bestw,(int)(b1-a1+1)); } (void)cnt;(void)lb; if(bestw>=3){ ll md=vo[(i+j)/2].d; cl.push_back({(int)bs.size(),md}); i=j; } else i++; }
            sort(cl.rbegin(),cl.rend()); for(size_t y=0;y<cl.size()&&D.size()<70;y++) D.push_back(cl[y].second);
            for(int y=0;y<m&&D.size()<110;y++) if(!U[y].amm&&(U[y].pf>.3f||U[y].fake)){ ll d=(U[y].buy?U[y].x:-U[y].x)*(U[y].fake?-1:1); D.push_back(d); } } }
        // refine: exact match uses the offset within the tolerance -> try the median itself, then snap to the votes
        int nd=(int)D.size(); vector<int> path(nb,0); if(nd>1&&nb){ vector<vector<int>> bk(nb,vector<int>(nd)); vector<double> sc(nd,-8),ns(nd); sc[0]=0; for(int b1=0;b1<nb;b1++){ int bi=0; for(int d=1;d<nd;d++) if(sc[d]>sc[bi]) bi=d; double sw=sc[bi]-8; const Q&q=bu[b1]; for(int d=0;d<nd;d++){ double p=sc[d]; int f=d; if(sw>p){ p=sw; f=bi; } double g=0; for(int u=0;u<q.ns;u++){ ll vv=q.st[u]+D[d]; if(vv>V0+50000000000LL||vv-U[q.i].x<279000000000000LL){ continue; } g=max(g,d?max(rnd(U[q.i].x,vv,q.ns),max(rnd(U[q.i].x,vv+15000000,q.ns*3),rnd(U[q.i].x,vv-15000000,q.ns*3))):rnd(U[q.i].x,vv,q.ns)); } if(g==0) g=-.55; if(D[d]+q.st[0]>V0+50000000000LL) g-=6; ns[d]=p+g; bk[b1][d]=f; } sc=ns; }
          int e=0; for(int d=0;d<nd;d++){ double x=sc[d]-(pool&&d!=1?9:0); if(x>sc[e]-(pool&&e!=1?9:0)) e=d; } for(int b1=nb-1;b1>=0;b1--){ path[b1]=e; e=bk[b1][e]; } }
        // write the offsets: a jump sits on the trade that explains it, else on the first trade after the last vote for the old value
        ll cur=nb?D[path[0]]:0; int pb=-1; vector<ll> of(m,0); int from=0; auto put=[&](int a1,int b1,ll d){ for(int i=a1;i<b1;i++) of[i]=d; };
        if(nb&&cur!=0){ } for(int b1=0;b1<nb;b1++){ ll d=D[path[b1]]; if(b1==0&&d!=0){ int hit=-1; for(int i=0;i<=bu[0].i;i++) if(!U[i].amm){ ll w=(U[i].buy?U[i].x:-U[i].x)*(U[i].fake?-1:1); if(llabs(w-d)<70000000LL){ hit=i; break; } } int at=hit>=0?hit:0; put(0,at,0); if(hit>=0) U[hit].fake^=1,U[hit].anch|=2; from=at; cur=d; }
            if(d!=cur){ ll jd=d-cur; int lo1=pb>=0?bu[pb].i:0,hi1=bu[b1].i,hit=-1; for(int i=lo1;i<=hi1;i++) if(!U[i].amm){ ll w=(U[i].buy?U[i].x:-U[i].x)*(U[i].fake?-1:1); if(llabs(w-jd)<70000000LL){ hit=i; break; } } int at=hit>=0?hit:hi1; if(hit>=0) U[hit].fake^=1,U[hit].anch|=2; put(from,at,cur); from=at; cur=d; } 
            { double g=0; const Q&q=bu[b1]; for(int u=0;u<q.ns;u++) g=max(g,max(rnd(U[q.i].x,q.st[u]+cur,q.ns),rnd(U[q.i].x,q.st[u]+cur+15000000,q.ns))); if(g>1.5) pb=b1; } }
        put(from,m,cur); for(int s=0;s<(int)sl.size();s++){ ll vv=sl[s].v; for(int i=sl[s].i0;i<sl[s].i1;i++){ bool of0=(U[i].fake&&!(U[i].anch&2))||(!U[i].fake&&(U[i].anch&2)); if(!of0) vv+=U[i].buy?-U[i].x:U[i].x; if(U[i].fake&&(U[i].anch&2)) {} U[i].v=vv+of[i]; } } }
}
// how good is a path: round amounts that fit, minus impossible states
static double grade(const T*U,int m,int&imp){ double s=0; imp=0; for(int i=0;i<m;i++){ if(U[i].amm||U[i].fake) continue; ll v=U[i].v; if(v<225000000000000LL||v>1073300000000000LL) imp++; if(U[i].buy){ ll b=v+U[i].x; double g=max(rnd(U[i].x,b,1),max(rnd(U[i].x,b+15000000,3),rnd(U[i].x,b-15000000,3))); s+=g>0?min(g,4.):-.3; } } return s; }
extern "C" { size_t tsz(){return sizeof(T);}
// rows of one coin after the other, in the order of the converter. st: first row per coin (nc+1). pool: 1 = coin already known to have moved to the pool. out: 0 untouched, else which repair won; mig: row of the move into the pool found now (-1 none)
void fix(T*A,int64_t nc,const int64_t*st,const uint8_t*pool,int8_t*how,int64_t*mig,int th){
  vector<thread> W; for(int k=0;k<th;k++) W.emplace_back([=]{ vector<T> best,cur,base; for(int64_t q=nc*k/th;q<nc*(k+1)/th;q++){ T*U=A+st[q]; int m=(int)(st[q+1]-st[q]); how[q]=0; mig[q]=-1; if(m<12) continue; int imp0; double g0=grade(U,m,imp0); 
      // the move into the pool since October: 90 to 206.95 million tokens to an account that never sells, the last curve trade of the coin
      int last=-1; for(int i=m-1;i>=0;i--) if(!U[i].amm){ last=i; break; } int mv=-1; ll amt=POOL; bool pl=pool[q];
      if(!pl){ for(int i=last;i>=0&&i>last-6;i--) if(U[i].buy&&U[i].x>=90000000000000LL&&U[i].x<=206950000000000LL&&U[i].v<200000000000000LL){ bool sells=false; for(int j=0;j<m;j++) if(!U[j].buy&&U[j].ac==U[i].ac) sells=true; bool sold=false; for(int j=0;j<m;j++) if(!U[j].amm&&!U[j].buy&&j>i) sold=true; if(!sells&&!sold){ mv=i; amt=U[i].x; } } }
      bool low=false; for(int i=0;i<m;i++) if(!U[i].amm&&!U[i].fake&&U[i].v<279800000000000LL-(mv>=0||pl?0:0)) { if(i!=mv) low=true; }
      if(mv<0&&imp0==0&&!low) continue;
      if(pl&&imp0==0) continue;
      base.assign(U,U+m); for(auto&t:base){ t.anch&=1; t.fake=(!t.amm&&t.pf>=.6f)?1:0; } if(mv>=0){ mig[q]=st[q]+mv; base[mv].amm=1; base[mv].fake=0; for(int i=mv+1;i<m;i++) if(!base[i].amm&&base[i].buy) base[i].fake=1; }
      ll endv=73000000000000LL+amt; bool pp=pl||mv>=0; double bg=-1e18; int bh=0;
      unordered_map<uint64_t,int> sell; for(auto&t:base) if(!t.buy) sell[t.ac]=1; vector<pair<uint64_t,int>> byac; for(int i=0;i<m;i++) if(base[i].buy&&!base[i].amm&&!sell.count(base[i].ac)) byac.push_back({base[i].ac,i}); sort(byac.begin(),byac.end());
      for(int h=1;h<=6;h++){ cur=base; int nm=0; if(h>1){ double tol=h==2||h==3?.02:h==4?.06:.02; int win=h==2||h==3?40:h==4?80:600; bool first=h==3||h==6; for(size_t y=0;y+1<byac.size();y++) if(byac[y].first==byac[y+1].first){ T&a=cur[byac[y].second],&b=cur[byac[y+1].second]; if(b.slot-a.slot<=win&&fabs((double)b.x/a.x-1)<tol){ (first?b:a).fake=1; nm++; } } if(!nm) continue; }
        decode(cur.data(),m,pp,endv); int imp; double g=grade(cur.data(),m,imp)-6.*imp-(h>1?.02*nm:0); if(pp){ ll e=0; for(int i=m-1;i>=0;i--) if(!cur[i].amm&&!cur[i].fake){ e=cur[i].v; break; } if(llabs(e-endv)>3000000000000LL) g-=12; } if(g>bg){ bg=g; bh=h; best=cur; } }
      if(bg<=g0-6.*imp0&&mv<0) continue; memcpy(U,best.data(),m*sizeof(T)); how[q]=bh; if(mv>=0){ U[mv].x=0; U[mv].v=amt; U[mv].buy=1; }
      ll v=V0; for(int i=0;i<m;i++){ T&t=U[i]; if(t.amm) continue; ll b=t.fake?t.v:t.v+(t.buy?t.x:-t.x); v=t.v; double va=(double)max(v,(ll)200000000000000LL),vb=(double)max(b,(ll)200000000000000LL); t.sol=t.fake?0:(float)(fabs(K/va-K/vb)/1e9); t.anch&=2; if(t.buy&&!t.fake&&(rnd(t.x,b,1)>1.5||rnd(t.x,b+15000000,1)>1.5||rnd(t.x,b-15000000,1)>1.5)) t.anch|=1; } } }); for(auto&t:W) t.join(); }
}
