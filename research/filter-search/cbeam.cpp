// Search for the best list of filters. A rule = up to D conditions (sign >= or <= limit). A coin is bought ONCE: at its first moment at which all conditions hold.
// Exact for every limit at once: running maximum / minimum per coin.
#include <cstdint>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <cstdio>
using namespace std;
struct Cond{ int16_t s; uint8_t dir,b; };            // dir 0: bin >= b ; 1: bin <= b   (bin 255 = unknown, never passes)
struct St{ vector<Cond> c; double score; int ex; double n,m; vector<float> bn; };
extern "C" {
// B: signs x rows (uint8 bins), coin index per row (sorted by coin, then time), blk per row, y: rows x E, use: block mask for choosing (1/0)
// out: up to mx rules: D conditions x3 (int32), then per rule: score, exit, n[NB], sum[NB]
int beam(int S,int64_t N,int E,int NB,const uint8_t*B,const int32_t*coin,const uint8_t*blk,const float*y,const uint8_t*use,const uint8_t*okS,int D,int W,double nmin,double lam,int mx,int32_t*oc,double*os){
  vector<St> beam,all; { St r; r.score=-1e9; beam.push_back(r); } int nb=64;
  vector<int32_t> R; vector<uint8_t> nw; vector<double> ub; double U=0; for(int b=0;b<NB;b++) U+=use[b];
  const int C=1+2*E; vector<double> dg((nb+2)*NB*C),dl((nb+2)*NB*C);
  for(int dep=0;dep<D;dep++){ vector<St> nx; vector<pair<double,double>> sig;
    for(auto&st:beam){ R.clear(); nw.clear(); int pc=-1; { size_t K=st.c.size(); for(int64_t r=0;r<N;r++){ if(!use[blk[r]]) continue; bool ok=true; for(size_t k=0;k<K&&ok;k++){ uint8_t v=B[(int64_t)st.c[k].s*N+r]; ok=v!=255&&(st.c[k].dir?v<=st.c[k].b:v>=st.c[k].b); } if(!ok) continue; R.push_back((int32_t)r); nw.push_back(coin[r]!=pc); pc=coin[r]; } }
      size_t n=R.size(); vector<St> loc;
      for(int s=0;s<S;s++){ if(!okS[s]) continue; const uint8_t*v=B+(int64_t)s*N; fill(dg.begin(),dg.end(),0); fill(dl.begin(),dl.end(),0); int hi=-1,lo=nb;
        for(size_t i=0;i<n;i++){ int32_t r=R[i]; if(nw[i]){ hi=-1; lo=nb; } int b=v[r]; if(b==255) continue; if(b>hi||b<lo){ const float*yy=y+(int64_t)r*E; int q=blk[r]; auto add=[&](vector<double>&d,int a,int z){ double*p=&d[(a*NB+q)*C],*o=&d[(z*NB+q)*C]; p[0]+=1;o[0]-=1; for(int e=0;e<E;e++){ double t=yy[e]; p[1+e]+=t;o[1+e]-=t;p[1+E+e]+=t*t;o[1+E+e]-=t*t; } };
            if(b>hi){ add(dg,hi+1,b+1); hi=b; }            // first hit for limits hi+1..b
            if(b<lo){ add(dl,b,lo); lo=b; } } }           // "<=" limits b..lo-1
        for(int dir=0;dir<2;dir++){ vector<double>&d=dir?dl:dg; vector<double> cur(NB*C,0); double bs=-1e18; St bst; for(int b=0;b<nb;b++){ for(int k=0;k<NB*C;k++) cur[k]+=d[b*NB*C+k]; double tn=0; bool few=false; for(int q=0;q<NB;q++) if(use[q]){ tn+=cur[q*C]; if(cur[q*C]<nmin/U*.35) few=true; } if(tn<nmin||few) continue;
            for(int e=0;e<E;e++){ double sm=0,s2=0,vb=0; for(int q=0;q<NB;q++) if(use[q]){ sm+=cur[q*C+1+e]; s2+=cur[q*C+1+E+e]; } double m=sm/tn; for(int q=0;q<NB;q++) if(use[q]){ double w=cur[q*C]; double z=cur[q*C+1+e]/w-m; vb+=w*w*z*z; } double se=sqrt(max(1e-9,s2/tn-m*m)/tn),sb=sqrt(vb)/tn; double sc=m-lam*max(se,sb);
              if(sc>bs){ bs=sc; bst.c=st.c; bst.c.push_back({(int16_t)s,(uint8_t)dir,(uint8_t)b}); bst.score=sc;bst.ex=e;bst.n=tn;bst.m=m; } } }
          if(bs>-1e17&&bs>st.score+1e-6) loc.push_back(bst); } }
      for(auto&q:loc) nx.push_back(q); }
    sort(nx.begin(),nx.end(),[](const St&a,const St&b){return a.score>b.score;}); vector<St> kp; for(auto&q:nx){ bool dup=false; for(auto&k:kp) if(fabs(k.score-q.score)<1e-9&&fabs(k.n-q.n)<.5){ dup=true; break; } if(!dup) kp.push_back(q); if((int)kp.size()>=W) break; }
    for(auto&q:kp) all.push_back(q); beam=kp; if(beam.empty()) break; }
  sort(all.begin(),all.end(),[](const St&a,const St&b){return a.score>b.score;}); int k=0; for(auto&q:all){ if(k>=mx) break; int32_t*o=oc+k*D*3; for(int j=0;j<D*3;j++) o[j]=-1; for(size_t j=0;j<q.c.size();j++){ o[j*3]=q.c[j].s;o[j*3+1]=q.c[j].dir;o[j*3+2]=q.c[j].b; } os[k*3]=q.score;os[k*3+1]=q.ex;os[k*3+2]=q.n; k++; } return k; }
// first moment per coin at which a rule holds -> row numbers
int64_t hits(int64_t N,const uint8_t*B,const int32_t*coin,int K,const int32_t*c,int64_t*o){ int64_t k=0; int pc=-1; for(int64_t r=0;r<N;r++){ if(coin[r]==pc) continue; bool ok=true; for(int j=0;j<K&&ok;j++){ uint8_t v=B[(int64_t)c[j*3]*N+r]; ok=v!=255&&(c[j*3+1]?v<=c[j*3+2]:v>=c[j*3+2]); } if(ok){ o[k++]=r; pc=coin[r]; } } return k; }
}
