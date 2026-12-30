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
struct H{ ll v; double s; int par; uint64_t mask; };      // hypothesis: tokens left, score, parent, which trades of the slot are fake
extern "C" { size_t tsz(){return sizeof(T);} size_t csz(){return sizeof(C);} void* tp(){return O.data();} void* cp(){return CC.data();} size_t cn(){return CC.size();}
size_t run(int64_t n,const int32_t*id,const int64_t*slot,const int64_t*ts,const uint64_t*tx,const uint64_t*src,const uint64_t*dst,const uint64_t*au,const int64_t*amt,const uint8_t*ty,int th,int mode){
  vector<int64_t> S; for(int64_t i=0;i<n;i++) if(!i||id[i]!=id[i-1]) S.push_back(i); S.push_back(n); int64_t nc=S.size()-1; vector<vector<T>> OO(th); vector<vector<C>> KK(th);
  auto work=[&](int k){ vector<T>&out=OO[k]; vector<C>&co=KK[k]; unordered_map<uint64_t,double> net; unordered_map<uint64_t,uint64_t> own; struct E{int64_t i;ll d;int tr;}; unordered_map<uint64_t,vector<E>> led;
    
    for(int64_t q=nc*k/th;q<nc*(k+1)/th;q++){ int64_t a=S[q],z=S[q+1]; C c; memset(&c,0,sizeof c); c.id=id[a]; c.s0=(int32_t)slot[a]; c.t0=(int32_t)ts[a]; net.clear(); own.clear(); led.clear(); uint64_t ltx=0; int64_t mt=-1;
      for(int64_t i=a;i<z;i++) if(ty[i]==0){ if(amt[i]==1000000000000000LL){ c.mints++; if(mt<0){ mt=i; ltx=tx[i]; } } else c.bad|=1; }
      if(mt<0||slot[mt]!=c.s0){ c.bad|=2; co.push_back(c); continue; }
      int64_t e=a; { int k3=0; int64_t ls=-1; while(e<z){ if(slot[e]!=ls){ ls=slot[e]; if(++k3>3) break; } e++; } }
      double best=0; for(int pass=0;pass<2&&!c.curve;pass++){ net.clear(); for(int64_t i=a;i<(pass?z:e);i++) if(ty[i]==2){ net[src[i]]-=amt[i]; net[dst[i]]+=amt[i]; } best=-1e6; for(auto&p:net) if(p.second<best){ best=p.second; c.curve=p.first; } }
      if(!c.curve){ c.bad|=4; co.push_back(c); continue; }
      size_t o0=out.size(); bool pdd=false; ll sold=0;
      for(int64_t i=a;i<z;i++) if(ty[i]==2) own[src[i]]=au[i];
      for(int64_t i=a;i<z;){ int64_t j=i; while(j<z&&slot[j]==slot[i]) j++;
        for(int ps=0;ps<2;ps++) for(int64_t x=i;x<j;){ int64_t y=x; while(y<j&&tx[y]==tx[x]) y++; bool lt=tx[x]==ltx; if(lt==(ps==0)){
            for(int64_t r=x;r<y;r++){ if(ty[r]!=2) continue; bool cu=src[r]==c.curve||dst[r]==c.curve;
              if(src[r]==c.curve&&!pdd){ c.pda=au[r]; pdd=true; }
              if(src[r]==c.curve&&amt[r]==POOL&&!c.pool){ uint64_t p=dst[r]; for(int64_t h=r+1;h<y;h++) if(ty[h]==2&&src[h]==p&&amt[h]==POOL) p=dst[h]; if(p==dst[r]) for(int64_t h=x;h<r;h++) if(ty[h]==2&&src[h]==p&&amt[h]==POOL) p=dst[h]; c.pool=p; c.tg=(int32_t)ts[r]; continue; }
              if(c.pool&&amt[r]==POOL&&(int32_t)ts[r]==c.tg) continue;      // the second hop into the pool
              bool po=c.pool&&(src[r]==c.pool||dst[r]==c.pool); if(!cu&&!po){ led[src[r]].push_back({r,-amt[r],-1}); led[dst[r]].push_back({r,amt[r],-1}); continue; }
              T t; memset(&t,0,sizeof t); t.id=c.id;t.slot=(int32_t)slot[r];t.t=(int32_t)ts[r]; t.amm=po; t.buy=po?src[r]==c.pool:src[r]==c.curve; t.x=amt[r]; if(cu&&po) continue;
              if(t.buy){ uint64_t p=dst[r]; for(int64_t h=r+1;h<y&&h<r+12;h++) if(ty[h]==2&&src[h]==p&&amt[h]==amt[r]&&dst[h]!=c.curve&&dst[h]!=c.pool){ p=dst[h]; c.hop++; break; } t.ac=dst[r]; (void)p; } else { t.ac=src[r]; t.wa=au[r]; }
              led[t.ac].push_back({r,t.buy?t.x:-t.x,(int)(out.size()-o0)}); if(lt&&t.buy&&!po&&!c.dev) c.dev=t.ac; if(lt&&t.buy&&!po&&t.ac==c.dev) c.devx+=t.x; (po?c.ng:c.nt)++; if(!po) sold+=t.buy?t.x:-t.x; out.push_back(t); } }
          x=y; }
        i=j; }
      int m=(int)(out.size()-o0); T*U=out.data()+o0;
      // ledger priors
      for(int i=0;i<m;i++) U[i].pf=.013f;
      for(auto&p:led){ auto&L=p.second; ll bal=0; bool outs=false,trd=false; for(auto&x:L){ bal+=x.d; if(x.d<0) outs=true; if(x.tr>=0) trd=true; } if(!trd) continue;
        if(!outs){ for(size_t i=0;i<L.size();i++) if(L[i].tr>=0){ int rep=0; for(size_t j=0;j<L.size();j++) if(j!=i&&L[j].tr>=0&&llabs(slot[L[j].i]-slot[L[i].i])<=8) rep++; U[L[i].tr].pf=rep?.35f:.09f; } continue; }
        if(bal==0){ for(auto&x:L) if(x.tr>=0) U[x.tr].pf=2e-4f; continue; }
        int sg=bal>0?1:-1; ll w=llabs(bal); vector<int> c1; for(size_t i=0;i<L.size();i++) if(L[i].tr>=0&&(L[i].d>0)==(sg>0)) c1.push_back(i); vector<int> hit; for(int i:c1) if(llabs(L[i].d)==w) hit.push_back(i);
        if(hit.size()){ for(int i:c1) U[L[i].tr].pf=2e-3f; for(int i:hit) U[L[i].tr].pf=(float)min(.97,1./hit.size()); }
        else if(c1.size()<=60){ bool f=false; for(size_t i=0;i<c1.size()&&!f;i++) for(size_t j=i+1;j<c1.size()&&!f;j++) if(llabs(L[c1[i]].d)+llabs(L[c1[j]].d)==w){ f=true; for(int u:c1) U[L[u].tr].pf=2e-3f; U[L[c1[i]].tr].pf=U[L[c1[j]].tr].pf=.95f; }
          if(!f&&c1.size()<=24) for(size_t i=0;i<c1.size()&&!f;i++) for(size_t j=i+1;j<c1.size()&&!f;j++) for(size_t h=j+1;h<c1.size()&&!f;h++) if(llabs(L[c1[i]].d)+llabs(L[c1[j]].d)+llabs(L[c1[h]].d)==w){ f=true; for(int u:c1) U[L[u].tr].pf=2e-3f; U[L[c1[i]].tr].pf=U[L[c1[j]].tr].pf=U[L[c1[h]].tr].pf=.93f; }
          if(!f&&sg<0) for(int i:c1) U[L[i].tr].pf=max(U[L[i].tr].pf,.05f); } }
      // the curve: true tokens left = running sum + offset. The offset jumps where a failed trade was counted or a real one is missing. Round amounts vote for it.
      if(mode){ for(int i=0;i<m;i++){ float&f=U[i].pf; f=f>.9f?.66f:f>=.3f&&f<.4f?.5f:f>.4f?.45f:f>.04f&&f<.06f?.4f:f; if(f>=.6f) U[i].fake=1; }
        struct S1{int i0,i1;ll v;}; vector<S1> sl; ll v=V0; for(int i=0;i<m;){ if(U[i].amm){ i++; continue; } int j=i; ll d=0; while(j<m&&!U[j].amm&&U[j].slot==U[i].slot){ if(!U[j].fake) d+=U[j].buy?-U[j].x:U[j].x; j++; } sl.push_back({i,j,v}); v+=d; i=j; }
        struct Q{int s,i,ns;ll st[8];}; vector<Q> bu; for(int s=0;s<(int)sl.size();s++){ int R[5],r=0; for(int i=sl[s].i0;i<sl[s].i1&&r<5;i++) if(!U[i].fake) R[r++]=i; if(r>4||r==0) { if(r>4){ int cnt=0; for(int i=sl[s].i0;i<sl[s].i1;i++) if(!U[i].fake&&U[i].buy&&cnt<3){ Q q; q.s=s;q.i=i;q.ns=1;q.st[0]=sl[s].v; bu.push_back(q); cnt++; } } continue; }
          for(int y=0;y<r;y++) if(U[R[y]].buy){ Q q; q.s=s;q.i=R[y];q.ns=0; for(int u=0;u<(1<<(r-1));u++){ ll vv=sl[s].v; int bit=0; for(int o=0;o<r;o++) if(o!=y){ if(u>>bit&1) vv+=U[R[o]].buy?-U[R[o]].x:U[R[o]].x; bit++; } q.st[q.ns++]=vv; } bu.push_back(q); } }
        int nb=(int)bu.size(); ll vend=v; vector<ll> D; D.push_back(0); if(c.pool) D.push_back(279900000000000LL-vend);
        if(nb>=3){ // is the plain sum enough? then no search
          int ok=0; for(auto&q:bu){ double g=0; for(int u=0;u<q.ns;u++) g=max(g,rnd(U[q.i].x,q.st[u],q.ns)); if(g>2) ok++; } int run=0,mxr=0; for(auto&q:bu){ double g=0; for(int u=0;u<q.ns;u++) g=max(g,rnd(U[q.i].x,q.st[u],q.ns)); if(g>2) run=0; else mxr=max(mxr,++run); }
          if(mxr>=5||(c.pool&&llabs(D[1])>3000000)){
            struct V{ll d;int b;}; vector<V> vo; for(int b1=0;b1<nb;b1++){ const Q&q=bu[b1]; ll x=U[q.i].x; for(int u=0;u<q.ns;u++){ if(q.st[u]-x<250000000000000LL) continue; double nn=nsol(x,q.st[u])/1e9; if(!(nn>.004)) continue; for(int k=0;k<4;k++){ double g=nn*F[k],lo=g*.6,hi=g*1.6; double dec=pow(10,floor(log10(lo))); for(int w=0;w<2;w++,dec*=10) for(double z0:NICE){ double G=z0*dec; if(G<lo||G>hi) continue; double s1=G/F[k]*1e9; double xx=(double)x,vt=(xx+sqrt(xx*xx+4*K*xx/s1))/2; ll d=(ll)(vt-(double)q.st[u]); if(vt>1.0731e15||vt-xx<2.798e14) continue; vo.push_back({d,b1}); } } } }
            sort(vo.begin(),vo.end(),[](const V&x,const V&y){return x.d<y.d;}); vector<pair<int,ll>> cl; size_t i=0; const ll tol=60000000LL; // 60 tokens
            while(i<vo.size()){ size_t j=i; int cnt=0,lb=-1; vector<int> bs; while(j<vo.size()&&vo[j].d-vo[i].d<=tol) bs.push_back(vo[j++].b); sort(bs.begin(),bs.end()); bs.erase(unique(bs.begin(),bs.end()),bs.end()); // votes close in time count
              int bestw=0; for(size_t a1=0,b1=0;b1<bs.size();b1++){ while(bs[b1]-bs[a1]>60) a1++; bestw=max(bestw,(int)(b1-a1+1)); } (void)cnt;(void)lb; if(bestw>=3){ ll md=vo[(i+j)/2].d; cl.push_back({(int)bs.size(),md}); i=j; } else i++; }
            sort(cl.rbegin(),cl.rend()); for(size_t y=0;y<cl.size()&&D.size()<70;y++) D.push_back(cl[y].second);
            for(int y=0;y<m&&D.size()<110;y++) if(!U[y].amm&&(U[y].pf>.3f||U[y].fake)){ ll d=(U[y].buy?U[y].x:-U[y].x)*(U[y].fake?-1:1); D.push_back(d); } } }
        // refine: exact match uses the offset within the tolerance -> try the median itself, then snap to the votes
        int nd=(int)D.size(); vector<int> path(nb,0); if(nd>1&&nb){ vector<vector<int>> bk(nb,vector<int>(nd)); vector<double> sc(nd,-8),ns(nd); sc[0]=0; for(int b1=0;b1<nb;b1++){ int bi=0; for(int d=1;d<nd;d++) if(sc[d]>sc[bi]) bi=d; double sw=sc[bi]-8; const Q&q=bu[b1]; for(int d=0;d<nd;d++){ double p=sc[d]; int f=d; if(sw>p){ p=sw; f=bi; } double g=0; for(int u=0;u<q.ns;u++){ ll vv=q.st[u]+D[d]; if(vv>V0+50000000000LL||vv-U[q.i].x<279000000000000LL){ continue; } g=max(g,d?max(rnd(U[q.i].x,vv,q.ns),max(rnd(U[q.i].x,vv+15000000,q.ns*3),rnd(U[q.i].x,vv-15000000,q.ns*3))):rnd(U[q.i].x,vv,q.ns)); } if(g==0) g=-.55; if(D[d]+q.st[0]>V0+50000000000LL) g-=6; ns[d]=p+g; bk[b1][d]=f; } sc=ns; }
          int e=0; for(int d=0;d<nd;d++){ double x=sc[d]-(c.pool&&d!=1?9:0); if(x>sc[e]-(c.pool&&e!=1?9:0)) e=d; } for(int b1=nb-1;b1>=0;b1--){ path[b1]=e; e=bk[b1][e]; } }
        // write the offsets: a jump sits on the trade that explains it, else on the first trade after the last vote for the old value
        ll cur=nb?D[path[0]]:0; int pb=-1; vector<ll> of(m,0); int from=0; auto put=[&](int a1,int b1,ll d){ for(int i=a1;i<b1;i++) of[i]=d; };
        if(nb&&cur!=0){ } for(int b1=0;b1<nb;b1++){ ll d=D[path[b1]]; if(b1==0&&d!=0){ int hit=-1; for(int i=0;i<=bu[0].i;i++) if(!U[i].amm){ ll w=(U[i].buy?U[i].x:-U[i].x)*(U[i].fake?-1:1); if(llabs(w-d)<70000000LL){ hit=i; break; } } int at=hit>=0?hit:0; put(0,at,0); if(hit>=0) U[hit].fake^=1,U[hit].anch|=2; from=at; cur=d; }
            if(d!=cur){ ll jd=d-cur; int lo1=pb>=0?bu[pb].i:0,hi1=bu[b1].i,hit=-1; for(int i=lo1;i<=hi1;i++) if(!U[i].amm){ ll w=(U[i].buy?U[i].x:-U[i].x)*(U[i].fake?-1:1); if(llabs(w-jd)<70000000LL){ hit=i; break; } } int at=hit>=0?hit:hi1; if(hit>=0) U[hit].fake^=1,U[hit].anch|=2; put(from,at,cur); from=at; cur=d; } 
            { double g=0; const Q&q=bu[b1]; for(int u=0;u<q.ns;u++) g=max(g,max(rnd(U[q.i].x,q.st[u]+cur,q.ns),rnd(U[q.i].x,q.st[u]+cur+15000000,q.ns))); if(g>1.5) pb=b1; } }
        put(from,m,cur); for(int s=0;s<(int)sl.size();s++){ ll vv=sl[s].v; for(int i=sl[s].i0;i<sl[s].i1;i++){ bool of0=(U[i].fake&&!(U[i].anch&2))||(!U[i].fake&&(U[i].anch&2)); if(!of0) vv+=U[i].buy?-U[i].x:U[i].x; if(U[i].fake&&(U[i].anch&2)) {} U[i].v=vv+of[i]; } } }
      // SOL per trade from the tokens left before and after
      ll v=V0,pv=POOL; for(int i=0;i<m;i++){ T&t=U[i]; if(t.amm){ if(!t.fake) pv+=t.buy?-t.x:t.x; t.v=pv; } else { ll b=v; if(mode) v=t.v; else { v+=t.buy?-t.x:t.x; t.v=v; } b=t.fake?v:t.v+(t.buy?t.x:-t.x); double va=(double)max(v,(ll)200000000000000LL),vb=(double)max(b,(ll)200000000000000LL); t.sol=t.fake?0:(float)(fabs(K/va-K/vb)/1e9); if(t.buy&&!t.fake){ c.nbuy++; if(rnd(t.x,b,1)>1.5||rnd(t.x,b+15000000,1)>1.5||rnd(t.x,b-15000000,1)>1.5){ t.anch|=1; c.nround++; } } }
        if(!t.wa){ auto it=own.find(t.ac); if(it!=own.end()) t.wa=it->second; } c.nfake+=t.fake; }
      if(c.dev){ auto it=own.find(c.dev); if(it!=own.end()) c.devw=it->second; } co.push_back(c); } };
  vector<thread> W; for(int k=0;k<th;k++) W.emplace_back(work,k); for(auto&t:W) t.join(); O.clear(); CC.clear(); for(auto&x:OO) O.insert(O.end(),x.begin(),x.end()); for(auto&x:KK) CC.insert(CC.end(),x.begin(),x.end()); return O.size(); }
static inline uint64_t hs(const char*s,int64_t l){ uint64_t h=0xcbf29ce484222325ULL^l; int64_t i=0; for(;i+8<=l;i+=8){ uint64_t x; memcpy(&x,s+i,8); h=(h^x)*0x9E3779B97F4A7C15ULL; h^=h>>29; } uint64_t x=0; memcpy(&x,s+i,l-i); h=(h^x)*0x9E3779B97F4A7C15ULL; return h^(h>>32); }
void hashes(const char*d,const int64_t*off,int64_t n,uint64_t*o,int th){ vector<thread> W; for(int k=0;k<th;k++) W.emplace_back([=]{ for(int64_t i=n*k/th;i<n*(k+1)/th;i++) o[i]=hs(d+off[i],off[i+1]-off[i]); }); for(auto&t:W) t.join(); }
}
