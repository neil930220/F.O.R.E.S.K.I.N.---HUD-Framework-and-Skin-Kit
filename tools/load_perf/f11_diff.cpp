#include "skin.h"
#include <cstdio>
#include <set>
#include <cstring>
#include <chrono>
static bool IsStock(const std::string&s){return s.size()>6&&strncasecmp(s.c_str(),"Stock.",6)==0;}
static bool IsForeign(const std::string&s){return s.size()>8&&strncasecmp(s.c_str(),"Foreign.",8)==0;}
static std::string run(const IniIndex&pushed,const SkinFile&sk,std::set<std::string>&w,int&stock,int&fgn,int&pal,size_t&nd){
 IniIndex now;now.Build(sk);std::vector<std::pair<std::string,std::string>> diff;
 auto add=[&](const std::string&k){size_t c=k.find('\x1f');diff.emplace_back(k.substr(0,c),k.substr(c+1));};
 for(auto&kv:now.kv){auto it=pushed.kv.find(kv.first);if(it==pushed.kv.end()||it->second!=kv.second)add(kv.first);}
 for(auto&kv:pushed.kv)if(!now.kv.count(kv.first))add(kv.first);
 nd=diff.size();
 for(auto&d:diff){bool was=!pushed.Get(d.first,"Widget").empty(),is=!now.Get(d.first,"Widget").empty();
  if(was!=is)return "["+d.first+"] widget added/removed";
  if(is)w.insert(d.first);else if(d.first=="palette")pal++;else if(IsStock(d.first))stock++;else if(IsForeign(d.first))fgn++;else return "["+d.first+"] "+d.second;}
 return "";}
int main(int,char**v){std::string b=v[1];SkinFile s;s.Load(b+"/eft/config/FORESKIN/Skins/EFT/skin.ini");
 s.AddFile(b+"/condom/config/FORESKIN/Addons/CONDOM/addon.ini");s.AddFile(b+"/sack/config/FORESKIN/Addons/SACK/addon.ini");
 IniIndex pushed;pushed.Build(s);
 struct T{const char*name;void(*f)(SkinFile&);} tests[]={
  {"no change",[](SkinFile&){}},
  {"HP X",[](SkinFile&f){f.Set("HP","X","33");}},
  {"key case only",[](SkinFile&f){for(auto&l:f.lines)if(l.kind==IniLine::kKey&&l.section=="HP"&&l.key=="X"){l.key="x";break;}}},
  {"key removed",[](SkinFile&f){for(auto&l:f.lines)if(l.kind==IniLine::kKey&&l.section=="HP"&&l.key=="Y"){l.kind=IniLine::kOther;break;}}},
  {"palette",[](SkinFile&f){for(auto&l:f.lines)if(l.kind==IniLine::kKey&&IniEquals(l.section,"Palette")){l.value="1,2,3";break;}}},
  {"stock",[](SkinFile&f){for(auto&l:f.lines)if(l.kind==IniLine::kKey&&IsStock(l.section)){l.value+="0";break;}}},
  {"new widget",[](SkinFile&f){f.Set("Brand","Widget","Text");}},
  {"[Skin] key",[](SkinFile&f){f.Set("Skin","Version","9");}},
  {"CONDOM widget colour",[](SkinFile&f){f.Set("CdmLine9","Color","255,0,0");}},
 };
 for(auto&t:tests){SkinFile n=s;t.f(n);std::set<std::string> w;int st=0,fg=0,pa=0;size_t nd=0;auto t0=std::chrono::steady_clock::now();auto r=run(pushed,n,w,st,fg,pa,nd);double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t0).count();
  printf("%-22s diff %zu, widgets %zu stock %d foreign %d palette %d -> %s (%.2f ms)\n",t.name,nd,w.size(),st,fg,pa,r.empty()?"partial":("FULL: "+r).c_str(),ms);}
}
