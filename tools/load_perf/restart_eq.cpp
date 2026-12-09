// old vs new ComputeRestart core (seen order, value diffs, widget flags) on EFT + CONDOM + SACK, with mutations
#include "skin.h"
#include <unordered_set>
#include <chrono>
#include <cstdio>
#include <random>
using C=std::chrono::steady_clock;
static double ms(C::time_point a){return std::chrono::duration<double,std::milli>(C::now()-a).count();}
struct R{std::string s,k,a,b;bool was,is;};
static std::vector<R> oldWay(const SkinFile&B,const SkinFile&S){
 std::vector<std::pair<std::string,std::string>> seen;
 auto add=[&](const SkinFile&f){for(auto&l:f.lines){if(l.kind!=IniLine::kKey)continue;bool d=false;for(auto&x:seen)if(IniEquals(x.first,l.section)&&IniEquals(x.second,l.key))d=true;if(!d)seen.emplace_back(l.section,l.key);}};
 add(B);add(S);std::vector<R> out;
 for(auto&k:seen){auto a=B.Get(k.first,k.second),b=S.Get(k.first,k.second);if(a==b)continue;out.push_back({k.first,k.second,a,b,!B.Get(k.first,"Widget").empty(),!S.Get(k.first,"Widget").empty()});}
 return out;}
static std::vector<R> newWay(const SkinFile&B,const SkinFile&S){
 std::vector<std::pair<std::string,std::string>> seen;std::unordered_set<std::string> sk;
 auto add=[&](const SkinFile&f){for(auto&l:f.lines){if(l.kind!=IniLine::kKey)continue;if(sk.insert(IniIndex::Key(l.section,l.key)).second)seen.emplace_back(l.section,l.key);}};
 add(B);add(S);IniIndex ib,is;ib.Build(B);is.Build(S);std::vector<R> out;
 for(auto&k:seen){auto a=ib.Get(k.first,k.second),b=is.Get(k.first,k.second);if(a==b)continue;out.push_back({k.first,k.second,a,b,!ib.Get(k.first,"Widget").empty(),!is.Get(k.first,"Widget").empty()});}
 return out;}
static bool same(const std::vector<R>&x,const std::vector<R>&y){if(x.size()!=y.size())return false;for(size_t i=0;i<x.size();i++){auto&a=x[i];auto&b=y[i];if(a.s!=b.s||a.k!=b.k||a.a!=b.a||a.b!=b.b||a.was!=b.was||a.is!=b.is)return false;}return true;}
int main(int,char**v){
 std::string base=v[1];SkinFile s;s.Load(base+"/eft/config/FORESKIN/Skins/EFT/skin.ini");
 s.AddFile(base+"/condom/config/FORESKIN/Addons/CONDOM/addon.ini");s.AddFile(base+"/sack/config/FORESKIN/Addons/SACK/addon.ini");
 std::mt19937 rng(7);int fails=0,runs=0;
 for(int t=0;t<40;t++){
  SkinFile b=s,n=s;
  int m=t==0?0:1+rng()%25;
  for(int i=0;i<m;i++){
   auto&L=n.lines[rng()%n.lines.size()];
   int op=rng()%5;
   if(L.kind==IniLine::kKey){
    if(op==0)L.value+="1";
    else if(op==1){for(auto&c:L.key)c=toupper(c);}      // same key, other case
    else if(op==2)L.value="";
    else if(op==3)L.key="NewKey"+std::to_string(i);
    else {IniLine d=L;d.value="dup";n.lines.push_back(d);}   // a later duplicate (first one wins)
   } else if(L.kind==IniLine::kSection&&op<2){n.Set(L.section,"Widget","");}
   else if(op==4){n.Set("Brand"+std::to_string(i),"Widget","Text");}
  }
  auto t0=C::now();auto o=oldWay(b,n);double to=ms(t0);t0=C::now();auto w=newWay(b,n);double tn=ms(t0);
  runs++;if(!same(o,w)){fails++;printf("run %d: DIFFERENT (%zu vs %zu)\n",t,o.size(),w.size());}
  if(t<3||t==39)printf("run %d: %d mutations, %zu differing keys, old %.1f ms, new %.2f ms\n",t,m,o.size(),to,tn);
 }
 printf("%d runs, %d different\n",runs,fails);return fails;}
